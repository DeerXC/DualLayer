"""What grows: pines on the summit shoulder, cypresses round the church, olives in rows on the terraces, shrubs on the slopes. All is drawn and none of it is stood on.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from scipy.ndimage import gaussian_filter
from shapely.ops import unary_union

from .. import terrain as T, spec
from ..mesh import P

def pick_spread(cells, n, minsep, ij_xy):
    """The first n cells, in the order given, that are at least minsep from every one taken before (a grid makes this linear)."""
    taken = []; grid = {}
    m2 = minsep ** 2
    for (iy, ix) in cells:
        x, y = ij_xy(ix, iy)
        gx, gy = int(x // minsep), int(y // minsep)
        if any((x - a) ** 2 + (y - b) ** 2 < m2 for dx in (-1, 0, 1) for dy in (-1, 0, 1) for (a, b) in grid.get((gx + dx, gy + dy), ())):
            continue
        taken.append((x, y)); grid.setdefault((gx, gy), []).append((x, y))
        if len(taken) >= n:
            break
    return taken


def clear_of(t, blds):
    """Where nothing grows: the houses, the ways, the squares of the church and the lighthouse, the benches (a prepared shape)."""
    foot = unary_union([b['poly'].buffer(1.2) for b in blds]
                       + [LineString(w['p']).buffer(w['w'] / 2 + 1.1) for w in t['ways'] if not w.get('underground')]
                       + [Point(*spec.CHURCH_SQUARE).buffer(8.5), Point(*spec.LIGHTHOUSE).buffer(6.5)]
                       + [Point(*o['xy']).buffer(3.8) for o in t['overlooks'].values()])
    shapely.prepare(foot)
    return foot


def olives(mesh, t, seed, blds, spacing=3.4):
    """Olive trees in rows on the treads of the terraces (not on their walls), a little off the grid, as they are planted.

    Each place of the grid draws from a random generator of its own, seeded by its row and column: with one generator for all, a draw skipped on one
    terrace moved every olive after it, so a change of the ground anywhere moved them all (a crown was left in the air on the olive terraces)."""
    H = t['Hc']
    foot = clear_of(t, blds)
    gy, gx = np.gradient(H, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    for i, x in enumerate(np.arange(T.X0, T.X1, spacing)):
        for j, y in enumerate(np.arange(T.Y0, T.Y1, spacing)):
            rng = np.random.default_rng([seed, i, j])
            px, py = x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.6, 0.6)
            iy, ix = T.cell(px, py)
            if not (0 <= iy < T.NY and 0 <= ix < T.NX) or not t['terraced'][iy, ix] or slope[iy, ix] > 14 or t['lane'][iy, ix]:
                continue
            if foot.contains(Point(px, py)):
                continue
            z = float(H[iy, ix]); h = rng.uniform(2.4, 3.4)
            with mesh.part('wood', False):
                mesh.cyl((px, py), 0.16, 0.11, z - 0.1, z + h * 0.62, (0.36, 0.30, 0.24), n=5)      # into the crown: its foot is a face of the blob, not a point
            with mesh.part('foliage', False):
                mesh.blob(np.array([px, py, z + h * 0.72]), h * 0.42, 0.62, P['olive'], rng, colvar=0.12)


def trees(mesh, t, rng, blds):
    """Pines on the summit shoulder, cypresses round the church, shrubs on the slopes: none on a lane, a house or a bench. All are drawn and none is stood on."""
    H = t['Hc']
    foot = clear_of(t, blds)
    gy, gx = np.gradient(H, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    ok = t['land'] & (H > 1.5) & ~t['paved'] & ~t['stairm']
    xy = lambda ix, iy: (T.X0 + ix * T.RES, T.Y0 + iy * T.RES)

    def pick(mask, n, minsep, slope_max):
        ii = np.argwhere(mask & (slope < slope_max))
        rng.shuffle(ii)
        return pick_spread(ii, n, minsep, xy)
    lx, ly = spec.LIGHTHOUSE
    for (x, y) in pick(ok & (H > 18), 38, 4.0, 28):      # pines and shrubs on the summit shoulder
        if foot.contains(Point(x, y)) or (x - lx) ** 2 + (y - ly) ** 2 < 36:
            continue
        z = T.height_at(H, x, y); h = rng.uniform(4.5, 7.5)
        with mesh.part('wood', False):
            mesh.cyl((x, y), 0.18, 0.12, z - 0.2, z + h * 0.45, (0.3, 0.22, 0.18), n=6)
            with mesh.part('foliage', False):
                mesh.blob(np.array([x, y, z + h * 0.62]), h * 0.30, 0.85, P['pine'], rng, colvar=0.1)
    cx, cy = spec.CHURCH_SQUARE
    views = unary_union([LineString([a, b]).buffer(r) for a, b, r in spec.VIEWS])     # the lines of sight that the houses keep off (spec.VIEWS), the cypresses too
    for k in range(26):      # cypress round the church and the cemetery
        x = rng.uniform(-64, -50) if k < 16 else cx + 10.5 * math.cos(rng.uniform(0, 6.28))
        y = rng.uniform(-2, 14) if k < 16 else cy + 10.5 * math.sin(rng.uniform(0, 6.28))
        if foot.contains(Point(x, y)) or views.contains(Point(x, y)):
            continue
        z = T.height_at(H, x, y)
        if z < 5:
            continue
        with mesh.part('foliage', False):
            mesh.cone((x, y), 0.9, z - 0.2, z + rng.uniform(5.5, 8.0), P['cypress'], n=7, k=0.9)
    shrubs(mesh, t, rng, foot, ok, slope)
    return


def habitat(t, slope, ok):
    """How likely scrub is to grow at each cell, from 0 to 1: the product of what a hillside gives it, as a botanist or a landscape artist reads a slope.

        gentle ground   scrub holds on slopes up to 40 degrees and is thickest on the gentle ones: a cliff has none
        a hollow        the ground that is lower than its surroundings (water and soil run to it): the Laplacian of the height, smoothed over 4 m
        the foot of a wall  soil gathers where the ground meets a wall: within 2 m of a way, outside its edge
        the aspect      the south and the west faces are drier and have less, the north and the east more (a few in the sun)
        a patch         a noise of 12 m: the plants grow in colonies, and between them the ground is bare
    The paved ground, the ways (3 m round) and the buildings are not habitat.
    """
    H = t['Hc']
    gy, gx = np.gradient(H, T.RES)
    gentle = np.clip((40.0 - slope) / 30.0, 0.0, 1.0) ** 1.5
    lap = gaussian_filter(H, 4.0 / T.RES) - H                                           # positive in a hollow, negative on a ridge
    hollow = 1.0 / (1.0 + np.exp(-lap * 1.6))
    d_ways = ways_distance(t)
    foot = np.exp(-np.clip(d_ways - 3.0, 0.0, None) / 2.0) * (d_ways > 3.0)           # the foot of a wall, a lane: 3 to 5 m from it, strongest at 3
    aspect = 0.65 - 0.35 * np.clip(gy / np.maximum(np.hypot(gx, gy), 1e-6), -1, 1)       # a slope that faces north (the ground falls to the north: gy < 0) is moister
    rng = np.random.default_rng(91)
    n1 = gaussian_filter(rng.standard_normal(H.shape), 12.0 / T.RES); n1 = n1 / max(np.abs(n1).max(), 1e-9)
    patch = np.clip(0.5 + 1.4 * n1, 0.0, 1.0) ** 2
    p = gentle * (0.25 + 0.75 * hollow) * (0.45 + 0.55 * foot) * aspect * (0.15 + 0.85 * patch)
    p = np.where(ok & (d_ways > 3.0), p, 0.0)
    return p


def ways_distance(t):
    """The distance in metres from each cell to the nearest way that is walked (not underground)."""
    from scipy.ndimage import gaussian_filter, distance_transform_edt
    m = np.zeros(t['Hc'].shape, bool)
    for w in t['ways']:
        if w.get('underground'):
            continue
        for q in w['p'][::2]:
            iy, ix = T.cell(q[0], q[1])
            if 0 <= ix < T.NX and 0 <= iy < T.NY:
                m[iy, ix] = True
    return distance_transform_edt(~m) * T.RES


def shrubs(mesh, t, rng, foot, ok, slope):
    """Scrub in colonies, by `habitat`: cluster cores are put by Poisson-disk sampling in the habitat (at least 9 m apart: the colonies are apart), and each core has a big shrub, and two to
    four smaller round it, none the size of a person, in three kinds (olive green, grey-green, a dry yellow-green). About a seventh of the 1100 that were scattered at 1.6 m."""
    H = t['Hc']
    prob = habitat(t, slope, ok)
    iy, ix = np.nonzero(prob > 0.12)
    order = np.argsort(-prob[iy, ix] * rng.uniform(0.7, 1.0, len(iy)))                 # the best ground first, a little shaken
    cores = []
    kinds = [P['olive'], P['scrub'], tuple(np.clip(np.array(P['scrub']) * np.array([1.25, 1.1, 0.8]), 0, 1))]
    with mesh.part('foliage', False):
        for k in order:
            x, y = T.X0 + ix[k] * T.RES, T.Y0 + iy[k] * T.RES
            if foot.contains(Point(x, y)):
                continue
            if any((x - cx) ** 2 + (y - cy) ** 2 < 81.0 for cx, cy in cores):       # 9 m between the colonies
                continue
            if rng.random() > prob[iy[k], ix[k]] * 1.4:
                continue
            cores.append((x, y))
            z = T.height_at(H, x, y)
            if z < 2.5:
                continue
            col = kinds[int(rng.integers(0, len(kinds)))]
            r0 = rng.uniform(0.55, 0.95)
            mesh.blob(np.array([x, y, z + r0 * 0.3]), r0, 0.62, col, rng, colvar=0.12)
            for j in range(int(rng.integers(2, 5))):
                a = rng.uniform(0, 2 * math.pi); d = rng.uniform(0.7, 1.7)
                sx, sy = x + d * math.cos(a), y + d * math.sin(a)
                if foot.contains(Point(sx, sy)) or prob[T.cell(sx, sy)] < 0.05:
                    continue
                sz = T.height_at(H, sx, sy)
                r1 = r0 * rng.uniform(0.4, 0.75)
                mesh.blob(np.array([sx, sy, sz + r1 * 0.3]), r1, 0.62, col, rng, colvar=0.14)
            if len(cores) >= 140:
                break
