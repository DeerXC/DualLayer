"""Step 3: the tiles as one mesh. Two tiles share the lattice, so along a seam both have the same points before the planes were cut (`first`); each pair becomes one, at their mean."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from common import WIDE, WORK, Plan, areas, used

LEAST = 4.0           # m2: a smaller piece of rock is left out


def joined(pairs, n):
    return connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)), directed=False)[1]


def weld(tiles):
    v, first, f, n = [], [], [], 0
    for folder in tiles:
        with np.load(folder / 'fine.npz') as z:
            v.append(z['v']); first.append(z['first']); f.append(z['f'] + n)
            n += len(z['v'])
    v, first, f = (np.concatenate(a) for a in (v, first, f))
    seam = np.flatnonzero((abs((first[:, :2] + WIDE / 2) % WIDE - WIDE / 2) < 0.08).any(1))
    to = joined(seam[cKDTree(first[seam]).query_pairs(0.003, output_type='ndarray')], n)
    count = np.bincount(to)
    v = np.stack([np.bincount(to, v[:, k]) / count for k in range(3)], 1)
    f = to[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    piece = joined(np.r_[f[:, :2], f[:, 1:]], len(v))[f[:, 0]]
    f = f[np.bincount(piece, areas(v, f))[piece] > LEAST]
    keep, f = used(v, f)
    return v[keep], f


if __name__ == '__main__':
    D = Plan()
    v, f = weld([p.parent for p in sorted(WORK.glob('tile_*/fine.npz'))])
    way = D.at(D.way, v)
    np.savez(WORK / 'fine.npz', v=v, f=f, way=way)
    a, far = areas(v, f), way[f].mean(1)
    print('rock welded: %d triangles, %.0f m2, %.0f of them within 6 m of a way' % (len(f), a.sum(), a[far < 6].sum()))
