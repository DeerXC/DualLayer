"""What a mesh made by code needs to be drawn as hand-made art is: normals that go round where the surface does, and at each corner the share of the open sky it sees (`at_corners`).
What stands in the way of the sky is given as a question about places: a thing by itself (the ferry) has a lattice of the cells its triangles go through (`own_shade`), stones have the heights of
the ground and of what stands on it (parts/stonework.py Relief)."""
import numpy as np


def smooth_normals(tris, crease):
    """(n, 3, 3) the normal at each corner of the triangles: the mean, by area, of the faces that meet there within `crease` degrees of its own face; an edge sharper than that stays an edge."""
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    face = cross / np.maximum(np.linalg.norm(cross, axis=1, keepdims=True), 1e-12)
    _places, at = np.unique(np.round(tris.reshape(-1, 3), 3), axis=0, return_inverse=True)
    at = at.reshape(-1)
    order = np.argsort(at, kind='stable')
    start = np.r_[0, np.flatnonzero(np.diff(at[order])) + 1, len(order)]
    out, least = np.zeros((len(at), 3)), np.cos(np.radians(crease))
    for a, b in zip(start, start[1:]):                                    # the corners at one place
        own = order[a:b] // 3
        near = face[own] @ face[own].T > least
        out[order[a:b]] = near @ cross[own]
    length = np.linalg.norm(out, axis=1, keepdims=True)
    return np.where(length > 1e-12, out / np.maximum(length, 1e-12), np.repeat(face, 3, axis=0)).reshape(-1, 3, 3)


def sky_share(p, n, S, filled):
    """How much of the light of the sky the points p (m, 3) with normals n get, 0 .. 1. Rays spread over the half space of the normal, more of them near it, and each is marched out to the distances S['steps']
    (metres). `filled`: functions that say of places (m, 3) whether something is there; the share is the mean over them. A ray stopped near by loses more than one stopped far off,
    and one that goes down loses `down` of it, for what it meets there is lit."""
    k = np.arange(S['rays']) + 0.5
    r, a = np.sqrt(k / S['rays']), k * np.pi * (3.0 - np.sqrt(5.0))        # a sunflower: even over the disc, so weighed by the cosine over the half space
    side = np.cross(np.where(np.abs(n[:, 2:3]) < 0.895, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]]), n)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    up = np.cross(n, side)
    lost, far, start = np.zeros(len(p)), 1.25 * S['steps'][-1], p + n * S['off']
    for x, y, z in np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1.0 - r * r)], 1):
        d = side * x + up * y + n * z
        weight = np.where(d[:, 2] < 0.0, S['down'], 1.0) / len(filled)
        for there in filled:
            open_ = np.ones(len(p), bool)
            for s in S['steps']:
                hit = open_ & there(start + d * s)
                lost += np.where(hit, weight * (1.0 - s / far), 0.0)
                open_ &= ~hit
    return 1.0 - lost / S['rays'] * S['strength']


def at_corners(tris, normals, S, filled):
    """(n, 3) sky_share at the corners of the triangles; a corner that several share is asked once."""
    corners, back = np.unique(np.round(np.concatenate([tris.reshape(-1, 3), normals.reshape(-1, 3)], 1), 3), axis=0, return_inverse=True)
    return sky_share(corners[:, :3], corners[:, 3:], S, filled)[back.reshape(-1)].reshape(-1, 3)


def own_shade(tris, normals, S):
    """(n, 3) how much of the sky each corner sees past the thing itself: at_corners, asked of S['lattices'] lattices of cells of S['cell'] metres."""
    cell, shifts = S['cell'], S['lattices']
    lows = [tris.reshape(-1, 3).min(0) - (2 + e / shifts) * cell for e in range(shifts)]      # several lattices, each a part of a cell further: with one alone the shade under a rail that crosses it slantwise came in blots
    size = np.ceil((tris.reshape(-1, 3).max(0) + 2 * cell - lows[-1]) / cell).astype(int) + 1
    full = np.zeros((shifts, *size), bool)
    for t in tris:                                                        # each triangle fills the cells under points spread over it
        n = int(np.ceil(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])) / (0.7 * cell))) + 1
        i, j = np.triu_indices(n + 1)
        p = t[0] + (t[1] - t[0]) * ((j - i) / n)[:, None] + (t[2] - t[0]) * (i / n)[:, None]
        for e, low in enumerate(lows):
            q = ((p - low) / cell).astype(int)
            full[e, q[:, 0], q[:, 1], q[:, 2]] = True

    def lattice(low, cells):
        def there(q):
            i, j, k = np.clip(((q - low) / cell).astype(int), 0, size - 1).T
            return cells[i, j, k]
        return there
    return at_corners(tris, normals, S, [lattice(low, cells) for low, cells in zip(lows, full)])
