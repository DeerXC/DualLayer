"""Boulders and scree at the foot of the rock (docs/DESIGN.md 7.13, the detail of the slopes): stones that fell from the rock lie on the grass below it, more and
larger near it. Before, the grass met the rock at a clean line, as if the rock had never shed a stone.

    places  where they lie: on grass within `reach` m of rock and at least `below` m under it, its size and `way` m off the ways, off the houses; one chance in each square of
            `spacing` m, larger the nearer the rock
    scree   the small stones beside the ways, in heaps against the foot of the rock
    as_rocks  each as a rock of the kit (parts/beds.py): a few large broken faces, sunk into the ground by a share of its height
    stone   the small dry stone of the paths' edges (parts/edges.py): an icosahedron drawn out of true and flattened

The numbers are land.BOULDERS and land.SCREE.
"""
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

from .. import ground as G, land as L, terrain as T
from . import beacon

_T = (1 + 5 ** 0.5) / 2
ICO_V = np.array([(-1, _T, 0), (1, _T, 0), (-1, -_T, 0), (1, -_T, 0), (0, -1, _T), (0, 1, _T), (0, -1, -_T), (0, 1, -_T), (_T, 0, -1), (_T, 0, 1),
                  (-_T, 0, -1), (-_T, 0, 1)], float) / np.sqrt(1 + _T * _T)
ICO_F = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2),
         (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))


def places(t, kinds, clear):
    """The boulders on the map of `kinds`, `clear` as rockskin.Clearance gives it for every height: a list of (x, y, z, size, seed): z the lowest ground under it (terrain.footing), size the radius in metres, seed the stone's own chance."""
    b = L.BOULDERS
    s = L.GROUND['texel']
    XF, YF = G.texels()
    skin = t['rock'].height(XF, YF) > T.surface(t['Hc'], XF, YF) + 0.1
    rock = (kinds == G.KIND['rock']) | skin
    dist, (iy, ix) = distance_transform_edt(~rock, return_indices=True)
    dist = dist * s
    rng = np.random.default_rng(b['seed'])
    out = []
    H = t['Hc']
    for y in np.arange(T.Y0, T.Y1, b['spacing']):
        for x in np.arange(T.X0, T.X1, b['spacing']):
            px, py = x + rng.uniform(0, b['spacing']), y + rng.uniform(0, b['spacing'])
            chance, size, seed = rng.random(), rng.uniform(*b['size']), int(rng.integers(1 << 30))
            jx, jy = int((px - T.X0) / s), int((py - T.Y0) / s)
            if not (0 <= jy < kinds.shape[0] and 0 <= jx < kinds.shape[1]) or kinds[jy, jx] != G.KIND['grass'] or skin[jy, jx]:
                continue
            d = dist[jy, jx]
            if d > b['reach'] or chance > b['share'] * (1.0 - d / b['reach']):
                continue
            cj, ci = T.cell(px, py)
            r = size * (1.0 - 0.5 * d / b['reach'])
            if not (0 <= cj < T.NY and 0 <= ci < T.NX) or not t['land'][cj, ci] or clear[cj, ci] < b['way'] + r:
                continue     # (its own size and `way` m off a way: a stone of 0.8 m one metre off a way stood at its edge as a slab)
            at = np.array([px, XF[iy[jy, jx], ix[jy, jx]]]), np.array([py, YF[iy[jy, jx], ix[jy, jx]]])
            here, above = T.surface(H, *at)
            above = max(above, float(t['rock'].height(at[0][1], at[1][1])))
            z, steep = T.footing(lambda qx, qy: T.surface(H, qx, qy), px, py, r)
            if above - here < b['below'] or steep > L.STEEP:
                continue
            out.append((float(px), float(py), z, r, seed))
    return out


def scree(t, kinds):
    """The small stones at the foot of the rock beside the ways, rows as `places` gives them: in heaps, smaller the farther from the rock. They are drawn and stop nobody."""
    c, s = L.SCREE, L.GROUND['texel']
    XF, YF = G.texels()
    H, skin = t['Hc'], t['rock'].height(XF, YF)
    ground = T.surface(H, XF, YF)
    rock = (kinds == G.KIND['rock']) | (skin > ground + 0.1)
    dist, (iy, ix) = distance_transform_edt(~rock, return_indices=True)
    over = np.maximum(ground, skin)[iy, ix] - ground                              # how much higher the rock nearest stands
    rng = np.random.default_rng(c['seed'])
    heaps = gaussian_filter(rng.standard_normal(kinds.shape), c['heap'] / s)
    heaps = np.clip(0.5 + 0.6 * heaps / heaps.std(), 0.0, 1.0)
    X, Y = np.meshgrid(np.arange(T.X0, T.X1, c['spacing']), np.arange(T.Y0, T.Y1, c['spacing']))
    u = rng.random((5, *X.shape))
    X, Y = X + c['spacing'] * u[0], Y + c['spacing'] * u[1]
    jx = np.clip(((X - T.X0) / s).astype(int), 0, kinds.shape[1] - 1)
    jy = np.clip(((Y - T.Y0) / s).astype(int), 0, kinds.shape[0] - 1)
    cj, ci = np.clip(((Y - T.Y0) / T.RES).astype(int), 0, T.NY - 1), np.clip(((X - T.X0) / T.RES).astype(int), 0, T.NX - 1)
    near = 1.0 - dist[jy, jx] * s / c['reach']
    beside = distance_transform_edt(~(t['lane'] | t['quay'])) * T.RES <= c['way']
    bare = np.isin(kinds[jy, jx], [G.KIND[k] for k in ('earth', 'sand', 'lane')]) & (dist[jy, jx] * s < c['bare'])
    here = ((kinds[jy, jx] == G.KIND['grass']) | bare) & (near > 0.0) & (over[jy, jx] >= L.BOULDERS['below']) & (u[2] < c['share'] * heaps[jy, jx] * near)
    here &= beside[cj, ci] & t['land'][cj, ci] & ~t['footprint'][cj, ci]
    out = []
    for j, i in zip(*np.nonzero(here)):
        x, y = float(X[j, i]), float(Y[j, i])
        r = (c['size'][0] + (c['size'][1] - c['size'][0]) * u[3, j, i] ** 2) * (0.6 + 0.4 * near[j, i])       # few large ones
        z, steep = T.footing(lambda qx, qy: T.surface(H, qx, qy), x, y, r)
        if steep <= L.STEEP:
            out.append((x, y, z, float(r), int(u[4, j, i] * (1 << 30))))
    return out


def lay_scree(mesh, stones):
    """The small stones into `mesh`, in the tones of the rock (land.SCREE)."""
    c = L.SCREE
    colour = np.array(beacon.ROCK)
    with mesh.part('stone', False):
        for x, y, z, r, seed in stones:
            rng = np.random.default_rng(seed)
            stone(mesh, (x, y, z), r, rng, c['rough'], c['flat'], c['sink'], tuple(colour * rng.uniform(*c['tone'])))


def as_rocks(stones):
    """The boulders as rocks of the kit (parts/beds.py rocks): each a shape by the stone's own chance, twice its radius long, `wide` and `flat` of that across and high,
    turned to one of the joints of the rock it fell from (rockskin.heading) but for `turn` degrees, tipped by up to `tip` degrees, and sunk `sink` of its height into the ground."""
    b = L.BOULDERS
    rows = []
    for x, y, z, r, seed in stones:
        rng = np.random.default_rng(seed)
        a = np.radians(L.ROCKSKIN['joints'] + 45.0 * rng.integers(8) + rng.uniform(-b['turn'], b['turn']))
        tip, way = np.radians(rng.uniform(0, b['tip'])), rng.uniform(0, 2 * np.pi)
        up = np.array([np.sin(tip) * np.cos(way), np.sin(tip) * np.sin(way), np.cos(tip)])
        t = np.array([np.cos(a), np.sin(a), 0.0])
        t -= up * (t @ up)
        t /= np.linalg.norm(t)
        long, wide, high = 2 * r, 2 * r * rng.uniform(*b['wide']), 2 * r * rng.uniform(*b['flat'])
        rows.append((np.array([x, y, z + high * (0.5 - b['sink'])]), t, np.cross(up, t), up, np.array([long, wide, high]), int(rng.integers(L.KIT['count'])), rng.random()))
    return {k: np.array(v) for k, v in zip(('at', 't', 'u', 'n', 'size', 'shape', 'var'), zip(*rows))}


def stone(mesh, at, r, rng, rough, flat, sink, col):
    """One broken stone into the open part of `mesh`: an icosahedron of radius r with its corners drawn in or out by up to `rough`, flattened to `flat` of its
    height, turned by chance, its foot `sink` of its height under `at` (x, y, the ground's z)."""
    v = ICO_V * (1.0 + rng.uniform(-rough, rough, (len(ICO_V), 1)))
    v[:, 2] *= flat
    a = rng.uniform(0, 2 * np.pi)
    c, s_ = np.cos(a), np.sin(a)
    v = v @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1]])
    x, y, z = at
    v = v * r + (x, y, z + r * flat * (1.0 - 2.0 * sink))
    for f in ICO_F:
        mesh.tri(tuple(v[f[0]]), tuple(v[f[1]]), tuple(v[f[2]]), col)
