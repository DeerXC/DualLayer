"""Step 2: one tile of the rock, python art/rock/tile.py X Y: its field, the surface of it as a fine mesh, and that mesh cut into planes.

The surface of a worn field is soft as clay. What makes it stone is that it breaks in planes: every normal takes the mean of the neighbours that look nearly the same way (a bilateral
filter on the normals), so faces grow flat and the turns between them sharp, and then the points move onto the new faces.
"""
import hashlib
import sys

import numba as nb
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

from common import CELL, ROOT, WIDE, WORK, Plan, used
from field import Tile, field_of

RADIUS, ALIKE, ROUNDS = 0.30, 0.10, 12      # metres; 1 - the cosine of two normals that count as alike; how often the mean is taken
MOVES, MOST = 25, 0.10                      # how often the points move, and how far at most (metres)


def faces(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    a = np.linalg.norm(n, axis=1) + 1e-12
    n = n / a[:, None]
    n[a < 1e-10] = (0, 0, 1)
    return n, a


@nb.njit(parallel=True, fastmath=True)
def mean_of_alike(n, a, mid, start, near):
    out = np.empty_like(n)
    for i in nb.prange(len(n)):
        s = np.zeros(3)
        for k in range(start[i], start[i + 1]):
            j = near[k]
            d = 1 - (n[i, 0] * n[j, 0] + n[i, 1] * n[j, 1] + n[i, 2] * n[j, 2])
            e = mid[i] - mid[j]
            s += a[j] * np.exp(-(d / ALIKE) ** 2 - (e * e).sum() / (0.5 * RADIUS * RADIUS)) * n[j]
        out[i] = s / (np.sqrt((s * s).sum()) + 1e-12)
    return out


@nb.njit(fastmath=True)
def onto_faces(v, start, f, n):
    """The points moved until each triangle looks along its new normal n."""
    count = np.zeros(len(v))
    for t in range(len(f)):
        for k in range(3):
            count[f[t, k]] += 1
    for _ in range(MOVES):
        d = np.zeros_like(v)
        for t in range(len(f)):
            m = (v[f[t, 0]] + v[f[t, 1]] + v[f[t, 2]]) / 3
            for k in range(3):
                d[f[t, k]] += n[t] * ((m - v[f[t, k]]) * n[t]).sum()
        for i in range(len(v)):
            q = v[i] + d[i] / max(count[i], 1) - start[i]
            v[i] = start[i] + q * min(1.0, MOST / (np.sqrt((q * q).sum()) + 1e-12))
    return v


def planes(v, f):
    """(points, normals of the points) of the mesh cut into planes. The mean runs over groups of faces of one 6 cm cell, so that a neighbourhood stays small."""
    n, a = faces(v, f)
    mid = v[f].mean(1)
    _, g = np.unique(np.c_[np.floor(mid / 0.06).astype(np.int64), (n > 0).astype(np.int64)], axis=0, return_inverse=True)
    g = g.reshape(-1)
    size = np.bincount(g, a)
    place = np.stack([np.bincount(g, a * mid[:, k]) / size for k in range(3)], 1)
    look = np.stack([np.bincount(g, a * n[:, k]) for k in range(3)], 1)
    look /= np.linalg.norm(look, axis=1, keepdims=True)
    lists = cKDTree(place).query_ball_point(place, RADIUS, workers=-1)
    start = np.r_[0, np.cumsum([len(q) for q in lists])].astype(np.int64)
    near = np.concatenate(lists).astype(np.int64)
    for _ in range(ROUNDS):
        look = mean_of_alike(look, size, place, start, near)
    new = look[g]
    w = onto_faces(v.copy(), v.copy(), f, new)
    points = np.zeros_like(w)
    for k in range(3):
        np.add.at(points, f[:, k], new * a[:, None])
    return w, points / np.maximum(np.linalg.norm(points, axis=1, keepdims=True), 1e-12)


def key_of(D, tile):
    """What the tile is made of, as one number: a tile whose number is the same is not made again."""
    k = hashlib.sha256()
    for name in ('field.py', 'tile.py'):
        k.update((ROOT / 'art' / 'rock' / name).read_bytes())
    (r0, c0), (r1, c1) = (np.array(D.grid(p[0], p[1])) for p in (tile.lo, tile.hi))
    at = np.s_[max(int(r0) - 1, 0):int(r1) + 3, max(int(c0) - 1, 0):int(c1) + 3]
    for a in (tile.blocks, D.H[at], D.may[at], D.steep[at], D.clear[(slice(None), *at)]):
        k.update(np.ascontiguousarray(a).tobytes())
    return k.hexdigest()


def make(D, x, y):
    folder = WORK / ('tile_%g_%g' % (x, y))
    tile = Tile(D, x, y)
    key = key_of(D, tile)
    if (folder / 'key').is_file() and (folder / 'key').read_text() == key:
        return 'as it was'
    folder.mkdir(parents=True, exist_ok=True)
    G, H = field_of(D, tile)
    np.savez_compressed(folder / 'field.npz', G=np.clip(G, -0.6, 1.6).astype(np.float16), H=H, lo=tile.lo)
    empty = dict(v=np.zeros((0, 3)), first=np.zeros((0, 3)), f=np.zeros((0, 3), np.int64))
    said = 'no rock'
    if G.min() < 0.0 < G.max():
        v, f, _, _ = marching_cubes(G, 0.0, spacing=(CELL,) * 3, gradient_direction='ascent')
        v, f = v + tile.lo, f.astype(np.int64)
        over = v[:, 2] - map_coordinates(H, ((v[:, 0] - tile.lo[0]) / CELL, (v[:, 1] - tile.lo[1]) / CELL), order=1)
        f = f[(over > -0.10)[f].any(1)]                              # what lies in the ground is left out
        if len(f):
            keep, f = used(v, f)
            v = v[keep]
            if (faces(v, f)[0] * slope_of(G, tile.lo, v[f].mean(1))).sum() < 0:
                f = f[:, ::-1].copy()
            w, n = planes(v, f)
            np.savez(folder / 'surface.npz', v=w, n=n)
            mid = v[f].mean(1)
            mine = (mid[:, 0] >= x) & (mid[:, 0] < x + WIDE) & (mid[:, 1] >= y) & (mid[:, 1] < y + WIDE)
            keep, own = used(v, f[mine])
            empty, said = dict(v=w[keep], first=v[keep], f=own), '%d triangles' % mine.sum()
    np.savez(folder / 'fine.npz', **empty)
    (folder / 'key').write_text(key)
    return said


def slope_of(G, lo, p):
    """Which way the field grows at the points p: out of the stone."""
    return np.stack([map_coordinates(G, ((p + e - lo) / CELL).T, order=1) - map_coordinates(G, ((p - e - lo) / CELL).T, order=1) for e in np.eye(3) * CELL], 1)


if __name__ == '__main__':
    x, y = float(sys.argv[1]), float(sys.argv[2])
    print('rock tile %g %g: %s' % (x, y, make(Plan(), x, y)), flush=True)
