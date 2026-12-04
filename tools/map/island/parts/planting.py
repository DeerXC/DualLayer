"""What grows: pines on the summit shoulder, cypresses round the church, olives in rows on the terraces, shrubs on the slopes. All is drawn and none of it is stood on.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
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


def olives(mesh, t, rng, blds, spacing=3.4):
    """Olive trees in rows on the treads of the terraces (not on their walls), a little off the grid, as they are planted."""
    H = t['Hc']
    foot = clear_of(t, blds)
    gy, gx = np.gradient(H, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    for x in np.arange(T.X0, T.X1, spacing):
        for y in np.arange(T.Y0, T.Y1, spacing):
            px, py = x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.6, 0.6)
            iy, ix = T.cell(px, py)
            if not (0 <= iy < T.NY and 0 <= ix < T.NX) or not t['terraced'][iy, ix] or slope[iy, ix] > 14 or t['lane'][iy, ix]:
                continue
            if foot.contains(Point(px, py)):
                continue
            z = float(H[iy, ix]); h = rng.uniform(2.4, 3.4)
            with mesh.part('wood', False):
                mesh.cyl((px, py), 0.16, 0.11, z - 0.1, z + h * 0.5, (0.36, 0.30, 0.24), n=5)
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
    for k in range(26):      # cypress round the church and the cemetery
        x = rng.uniform(-64, -50) if k < 16 else cx + 10.5 * math.cos(rng.uniform(0, 6.28))
        y = rng.uniform(-2, 14) if k < 16 else cy + 10.5 * math.sin(rng.uniform(0, 6.28))
        if foot.contains(Point(x, y)):
            continue
        z = T.height_at(H, x, y)
        if z < 5:
            continue
        with mesh.part('foliage', False):
            mesh.cone((x, y), 0.9, z - 0.2, z + rng.uniform(5.5, 8.0), P['cypress'], n=7, k=0.9)
    with mesh.part('foliage', False):
        for (x, y) in pick(ok, 1100, 1.6, 58):      # shrubs on the slopes
            if foot.contains(Point(x, y)):
                continue
            z = T.height_at(H, x, y)
            if z < 2.5:
                continue
            r = rng.uniform(0.45, 1.0)
            mesh.blob(np.array([x, y, z + r * 0.3]), r, 0.6, P['scrub'] if rng.random() < 0.7 else P['olive'], rng, colvar=0.14)
