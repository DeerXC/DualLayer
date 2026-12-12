"""What grows: pines on the summit shoulder, cypresses round the church, olives in rows on the terraces, shrubs on the slopes. All is drawn and none of it is stood on.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from scipy.ndimage import gaussian_filter
from shapely.ops import unary_union

from .. import land as L, terrain as T, spec
from ..geo import seeded
from ..mesh import P
from . import terraces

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
    walls = terraces.near(t['terrace_walls'], L.TERRACE_WALL['olive'])          # nor in a wall of the terraces, nor against its face
    gy, gx = np.gradient(H, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    for i, x in enumerate(np.arange(T.X0, T.X1, spacing)):
        for j, y in enumerate(np.arange(T.Y0, T.Y1, spacing)):
            rng = seeded(seed, i, j)
            px, py = x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.6, 0.6)
            iy, ix = T.cell(px, py)
            if not (0 <= iy < T.NY and 0 <= ix < T.NX) or not t['terraced'][iy, ix] or slope[iy, ix] > 14 or t['lane'][iy, ix]:
                continue
            if foot.contains(Point(px, py)) or walls.contains(Point(px, py)):
                continue
            z = float(H[iy, ix]); h = rng.uniform(2.4, 3.4)
            mesh.mark('olive', '%d %d' % (i, j), px, py, z)
            with mesh.part('wood', False):
                mesh.cyl((px, py), 0.16, 0.11, z - 0.1, z + h * 0.62, (0.36, 0.30, 0.24), n=5)      # into the crown: its foot is a face of the blob, not a point
            with mesh.part('foliage', False):
                mesh.blob(np.array([px, py, z + h * 0.72]), h * 0.42, 0.62, P['olive'], rng, colvar=0.12)


PINE_CELL, PINE_KEEP = 3.0, 0.7      # the grid of the pines' places on the summit shoulder (m) and the chance that a place that may have one has one
SHRUB_CELL = 9.0                     # the grid of the scrub's colonies (m): one core at most in each cell


def grid_places(seed, kind, cell, jitter, bounds=(T.X0, T.Y0, T.X1, T.Y1)):
    """The places of one kind of plant: a point near the middle of each cell of a grid of the island, each with a random generator of its own, seeded by the
    kind and the cell (geo.seeded), which draws the point first and then the plant. So a plant comes and goes with its own ground, and no other moves (DESIGN 7.10).
    Yields the name of the cell ('i j'), the point and the generator."""
    x0, y0, x1, y1 = bounds
    for i in range(int((x1 - x0) // cell)):
        for j in range(int((y1 - y0) // cell)):
            rng = seeded(seed, kind, i, j)
            yield '%d %d' % (i, j), x0 + (i + 0.5) * cell + rng.uniform(-jitter, jitter), y0 + (j + 0.5) * cell + rng.uniform(-jitter, jitter), rng


def trees(mesh, t, seed, blds):
    """Pines on the summit shoulder, cypresses round the church, shrubs on the slopes: none on a lane, a house or a bench. All are drawn and none is stood on.
    Each tree draws from a random generator of its own: with one for all, and its places picked from a shuffle of the ground, any change of the ground moved every tree."""
    H = t['Hc']
    foot = clear_of(t, blds)
    gy, gx = np.gradient(H, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    ok = t['land'] & (H > 1.5) & ~t['paved'] & ~t['stairm']
    lx, ly = spec.LIGHTHOUSE
    views = unary_union([LineString([a, b]).buffer(r) for a, b, r in spec.VIEWS])     # the lines of sight that the houses keep off (spec.VIEWS), the trees too
    for (key, x, y, rng) in grid_places(seed, 'pine', PINE_CELL, 0.8):      # pines on the summit shoulder
        iy, ix = T.cell(x, y)
        if not (0 <= iy < T.NY and 0 <= ix < T.NX) or not ok[iy, ix] or H[iy, ix] <= 18 or slope[iy, ix] >= 28 or rng.random() >= PINE_KEEP:
            continue
        if foot.contains(Point(x, y)) or views.contains(Point(x, y)) or (x - lx) ** 2 + (y - ly) ** 2 < 36:
            continue
        z = T.height_at(H, x, y); h = rng.uniform(4.5, 7.5)
        mesh.mark('pine', key, x, y, z)
        with mesh.part('wood', False):
            mesh.cyl((x, y), 0.18, 0.12, z - 0.2, z + h * 0.45, (0.3, 0.22, 0.18), n=6)
            with mesh.part('foliage', False):
                mesh.blob(np.array([x, y, z + h * 0.62]), h * 0.30, 0.85, P['pine'], rng, colvar=0.1)
    cx, cy = spec.CHURCH_SQUARE
    for k in range(26):      # cypress round the church and the cemetery, each a place of its own (k names it)
        rng = seeded(seed, 'cypress', k)
        x = rng.uniform(-64, -50) if k < 16 else cx + 10.5 * math.cos(rng.uniform(0, 6.28))
        y = rng.uniform(-2, 14) if k < 16 else cy + 10.5 * math.sin(rng.uniform(0, 6.28))
        if foot.contains(Point(x, y)) or views.contains(Point(x, y)):
            continue
        z = T.height_at(H, x, y)
        if z < 5:
            continue
        mesh.mark('cypress', k, x, y, z)
        with mesh.part('foliage', False):
            mesh.cone((x, y), 0.9, z - 0.2, z + rng.uniform(5.5, 8.0), P['cypress'], n=7, k=0.9)
    shrubs(mesh, t, seed, foot, ok, slope)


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


def shrubs(mesh, t, seed, foot, ok, slope):
    """Scrub in colonies, by `habitat`: at most one colony in each cell of a 9 m grid, drawn by a random generator of the cell's own (geo.seeded): its core is one of
    the cell's places of habitat over 0.12, the better ones likelier, and it is kept with a chance that grows with the habitat there. Each core has a big shrub,
    and two to four smaller round it, none the size of a person, in three kinds (olive green, grey-green, a dry yellow-green)."""
    H = t['Hc']
    prob = habitat(t, slope, ok)
    kinds = [P['olive'], P['scrub'], tuple(np.clip(np.array(P['scrub']) * np.array([1.25, 1.1, 0.8]), 0, 1))]
    with mesh.part('foliage', False):
        n = int(round(SHRUB_CELL / T.RES))
        for i in range(T.NX // n):
            for j in range(T.NY // n):
                p = prob[j * n:(j + 1) * n, i * n:(i + 1) * n]
                good = p > 0.12
                if not good.any():
                    continue
                rng = seeded(seed, 'shrub', i, j)
                w = np.where(good, p, 0.0).ravel()
                k = int(rng.choice(w.size, p=w / w.sum()))                          # the better the ground, the likelier the core is there
                iy, ix = j * n + k // n, i * n + k % n
                if rng.random() > prob[iy, ix] * 1.4:
                    continue
                x, y = T.X0 + ix * T.RES, T.Y0 + iy * T.RES
                if foot.contains(Point(x, y)):
                    continue
                z = T.height_at(H, x, y)
                if z < 2.5:
                    continue
                mesh.mark('shrubs', '%d %d' % (i, j), x, y, z)
                col = kinds[int(rng.integers(0, len(kinds)))]
                r0 = rng.uniform(0.55, 0.95)
                mesh.blob(np.array([x, y, z + r0 * 0.3]), r0, 0.62, col, rng, colvar=0.12)
                for _ in range(int(rng.integers(2, 5))):
                    a = rng.uniform(0, 2 * math.pi); d = rng.uniform(0.7, 1.7)
                    sx, sy = x + d * math.cos(a), y + d * math.sin(a)
                    if foot.contains(Point(sx, sy)) or prob[T.cell(sx, sy)] < 0.05:
                        continue
                    sz = T.height_at(H, sx, sy)
                    r1 = r0 * rng.uniform(0.4, 0.75)
                    mesh.blob(np.array([sx, sy, sz + r1 * 0.3]), r1, 0.62, col, rng, colvar=0.14)
