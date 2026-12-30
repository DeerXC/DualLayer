"""Step 5: the maps of the coarse mesh, read from the fields of the tiles, and the piece as the town takes it (art/rock_baked/island.npz, data/rock).

For every texel its place on the coarse mesh goes along the normal onto the surface of the field; there it reads the normal of the plane it lies in, the share of the sky it sees, and the
paint. The paint holds what a brush would: a wide face stays calm, the strokes stand where the stone turns, an edge is worn pale and a hollow dark. No light is in it: the sun is the
engine's.
"""
import sys

import numba as nb
import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from common import CELL, ROOT, WIDE, WORK, Plan
from field import chance

SIDE = 4096            # texels
CRUMB = 0.05           # square metres


@nb.njit(fastmath=True)
def at(A, p):
    """A field at the place p of its lattice."""
    x, y, z = (min(max(p[0], 0.0), A.shape[0] - 1.01), min(max(p[1], 0.0), A.shape[1] - 1.01), min(max(p[2], 0.0), A.shape[2] - 1.01))
    i, j, k = int(x), int(y), int(z)
    a, b, c = x - i, y - j, z - k
    low = (A[i, j, k] * (1 - a) + A[i + 1, j, k] * a) * (1 - b) + (A[i, j + 1, k] * (1 - a) + A[i + 1, j + 1, k] * a) * b
    high = (A[i, j, k + 1] * (1 - a) + A[i + 1, j, k + 1] * a) * (1 - b) + (A[i, j + 1, k + 1] * (1 - a) + A[i + 1, j + 1, k + 1] * a) * b
    return low * (1 - c) + high * c


@nb.njit(fastmath=True)
def growth(A, p, step):
    """The way in which a field grows at p, a unit vector: out of the stone."""
    n = np.zeros(3)
    for k in range(3):
        e = np.zeros(3)
        e[k] = step
        n[k] = at(A, p + e) - at(A, p - e)
    return n / (np.sqrt((n * n).sum()) + 1e-12)


@nb.njit
def drift(x, y, z, s):
    """Smooth noise, 0 .. 1."""
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    a, b, c = x - i, y - j, z - k
    a, b, c = a * a * (3 - 2 * a), b * b * (3 - 2 * b), c * c * (3 - 2 * c)
    r = 0.0
    for u in (0, 1):
        for w in (0, 1):
            for t in (0, 1):
                r += chance(i + u, j + w, k + t, s) * (a if u else 1 - a) * (b if w else 1 - b) * (c if t else 1 - c)
    return r


@nb.njit
def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


@nb.njit
def stroke(p, n, wide, long, seed):
    """The tone 0 .. 1 of the stroke of a flat brush at p. The strokes follow the slope of the face: long cells, each of one tone, with a ragged end. Their way is one of eight: the place
    is tens of metres from the origin, so a way that moved with every texel threw the strokes about."""
    hx, hy = -n[1], n[0]
    if np.sqrt(hx * hx + hy * hy) < 0.25:
        hx, hy = 1.0, 0.0
    turn = np.round(np.arctan2(hy, hx) / (np.pi / 4)) * (np.pi / 4)
    hx, hy = np.cos(turn), np.sin(turn)
    a0 = p[0] * hx + p[1] * hy
    b0 = p[2] if abs(n[2]) < 0.8 else -p[0] * hy + p[1] * hx
    a, b = a0 * 0.80 - b0 * 0.60, a0 * 0.60 + b0 * 0.80
    b += 0.25 * wide * (drift(a / 0.13, b / 0.13, 3.0, seed + 3) - 0.5)
    row = int(np.floor(b / wide))
    a += long * chance(row, 7, 1, seed) + 0.16 * long * (drift(a0 / 0.02, b0 / 0.02, 1.0, seed + 4) - 0.5)
    return chance(row, int(np.floor(a / long)), 2, seed)


@nb.njit
def paint_at(q, n, convex, wide, sky):
    """The tone of the paint, a half the stone's own colour. `convex`, `wide`: how far the field lies under its mean over some 10 and 30 cm: over 0 an edge, under 0 a hollow."""
    one, two = stroke(q, n, 0.15, 0.50, 11), stroke(q, n, 0.07, 0.24, 23)
    turn = min(max(ease(0.10, 0.42, convex) + 0.8 * ease(0.5, 1.6, abs(wide)), 0.0), 1.0)
    much = turn * ease(0.35, 0.55, drift(q[0] / 0.3, q[1] / 0.3, q[2] / 0.3, 6) + 0.35 * turn)
    tone = 0.5 + 0.12 * (drift(q[0] / 1.3, q[1] / 1.3, q[2] / 0.9, 9) - 0.5)
    tone += much * ((np.floor(one * 4) / 3 - 0.5) * 0.09 + (np.floor(two * 3) / 2 - 0.5) * 0.05)
    tone += 0.20 * ease(0.16, 0.38, convex + 0.08 * (two - 0.5) + 0.16 * (drift(q[0] / 0.4, q[1] / 0.4, q[2] / 0.4, 7) - 0.5))
    return tone - 0.13 * ease(0.10, 0.40, -convex) - 0.06 * ease(0.4, 2.0, -wide) - 0.06 * ease(0.0, 0.6, 1 - sky)


@nb.njit
def sky_at(q, n, G, H, lo):
    """The share of the sky that q sees: steps out along the normal; what the nearest stone or ground takes of the length of a step is lost."""
    lost = 0.0
    for step, weight in ((0.12, 0.22), (0.3, 0.26), (0.7, 0.28), (1.4, 0.24)):
        u = (q + n * step - lo) / CELL
        ground = H[min(max(int(u[0]), 0), H.shape[0] - 1), min(max(int(u[1]), 0), H.shape[1] - 1)]
        lost += weight * min(max(1 - min(at(G, u), (u[2] * CELL + lo[2] - ground) * 0.7) / step, 0.0), 1.0)
    return 1 - 0.72 * min(max(lost, 0.0), 1.0)


@nb.njit
def in_the_frame(n, n0, e1, e2, d1, d2):
    """The normal n in the frame of the texture on a triangle (its sides e1, e2; theirs in the map d1, d2), as the shader makes that frame from derivatives (MappedNormal)."""
    T = np.cross(e2, n0) * d1[0] + np.cross(n0, e1) * d2[0]
    B = np.cross(e2, n0) * d1[1] + np.cross(n0, e1) * d2[1]
    m = np.sign((np.cross(e1, e2) * n0).sum()) / np.sqrt(max((T * T).sum(), (B * B).sum()) + 1e-30)
    T, B = T * m, B * m
    det = (np.cross(T, B) * n0).sum()
    if abs(det) < 1e-6:
        return 0.0, 0.0
    a, b, c = (np.cross(n, B) * n0).sum() / det, (np.cross(T, n) * n0).sum() / det, max((np.cross(T, B) * n).sum() / det, 0.05)
    size = np.sqrt(a * a + b * b + c * c)
    return a / size, b / size


@nb.njit(parallel=True)
def draw(maps, done, v, f, uv, vn, G, H, near_mean, far_mean, planes, lo):
    """The triangles f into the maps (x, y of the normal, the paint, the sky). `done`: 2 a texel in a triangle, 1 one a little past its side, drawn so that no seam shows."""
    side = maps.shape[0]
    for t in nb.prange(len(f)):
        A, B, C = uv[t, 0] * side - 0.5, uv[t, 1] * side - 0.5, uv[t, 2] * side - 0.5
        det = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
        if abs(det) < 1e-9:
            continue
        pa, pb, pc = v[f[t, 0]], v[f[t, 1]], v[f[t, 2]]
        for y in range(max(int(min(A[1], B[1], C[1])) - 1, 0), min(int(max(A[1], B[1], C[1])) + 3, side)):
            for x in range(max(int(min(A[0], B[0], C[0])) - 1, 0), min(int(max(A[0], B[0], C[0])) + 3, side)):
                b = ((x - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (y - A[1])) / det
                c = ((B[0] - A[0]) * (y - A[1]) - (x - A[0]) * (B[1] - A[1])) / det
                a = 1 - b - c
                within = min(a, b, c)
                if within < -0.6 or (within < 0 and done[y, x] == 2):
                    continue
                if within < 0:
                    q = min(max(b, 0.0), 1.0)
                    r = min(max(c, 0.0), 1.0 - q)
                    if abs(q - b) * np.sqrt((B[0] - A[0]) ** 2 + (B[1] - A[1]) ** 2) + abs(r - c) * np.sqrt((C[0] - A[0]) ** 2 + (C[1] - A[1]) ** 2) > 2.2:
                        continue
                n0 = vn[f[t, 0]] * a + vn[f[t, 1]] * b + vn[f[t, 2]] * c
                n0 = n0 / (np.sqrt((n0 * n0).sum()) + 1e-12)
                place = (pa * a + pb * b + pc * c - lo) / CELL
                g = place.copy()
                for _ in range(5):                                    # onto the true surface
                    g = g - n0 * min(max(at(G, g) / CELL, -2.5), 2.5) * 0.8
                n = np.array([at(planes[0], place), at(planes[1], place), at(planes[2], place)]) + 0.07 * growth(G, g, 0.8)
                n = n / (np.sqrt((n * n).sum()) + 1e-12)
                q3 = g * CELL + lo
                sky = sky_at(q3, n, G, H, lo)
                nx, ny = in_the_frame(n, n0, pb - pa, pc - pa, uv[t, 1] - uv[t, 0], uv[t, 2] - uv[t, 0])
                maps[y, x, 0], maps[y, x, 1] = nx, ny
                maps[y, x, 2] = paint_at(q3, growth(far_mean, g, 1.5), at(near_mean, g) / CELL, at(far_mean, g) / CELL, sky)
                maps[y, x, 3] = sky
                done[y, x] = 2 if within >= 0 else 1


def plane_field(shape, lo, v, n):
    """The normals of the planes on the lattice, in the cells round the surface."""
    band = np.zeros(shape, bool)
    near = np.unique(np.rint((v - lo) / CELL).astype(int), axis=0)
    for d in np.stack(np.meshgrid(*[range(-3, 4)] * 3), -1).reshape(-1, 3):
        band[tuple(np.clip(near + d, 0, np.array(shape) - 1).T)] = True
    cells = np.argwhere(band)
    far, k = cKDTree(v).query(lo + cells * CELL, k=4, workers=-1)
    s = (n[k] / (far + 0.004)[..., None]).sum(1)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    out = np.zeros((3,) + tuple(shape), np.float32)
    out[:, cells[:, 0], cells[:, 1], cells[:, 2]] = s.T
    return np.stack([gaussian_filter(a, 0.9) for a in out])


def smooth_normals(v, f):
    """The normals of the points; those at one place have one, also across the cut between near and far."""
    side = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    _, same = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    same = same.reshape(-1)
    n = np.stack([np.bincount(same[f].ravel(), np.repeat(side[:, k], 3), same.max() + 1) for k in range(3)], 1)[same]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def crumbs(v, f):
    """The triangles of the pieces under CRUMB: what the thinning cut off a rim, a few triangles in the air."""
    _, at = np.unique(np.round(v, 3), axis=0, return_inverse=True)
    g = at.reshape(-1)[f]
    sides = np.concatenate([g[:, :2], g[:, 1:]])
    _, piece = connected_components(coo_matrix((np.ones(len(sides)), sides.T), shape=(g.max() + 1,) * 2), directed=False)
    area = 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    return np.bincount(piece[g[:, 0]], area)[piece[g[:, 0]]] < CRUMB


def in_the_way(D, v, f):
    """Which triangles the thinning of the mesh pushed into a way or a house, or before the face of a wall of a cut."""
    mid = v[f].mean(1)
    over = mid[:, 2] - D.at(D.H, mid)
    out = (over > 0.25) & (D.free(mid[:, :2], mid[:, 2] - 0.2) < -0.1)
    points = shapely.points(mid[:, :2])
    for line, top in D.walls:
        wall = shapely.LineString(line)
        along = shapely.line_locate_point(wall, points)
        out |= (over > 0.25) & (along > 0.45) & (along < wall.length - 0.45) & (mid[:, 2] < top + 0.05) & (shapely.distance(wall, points) < 0.33)
    return out


def main():
    D = Plan()
    with np.load(WORK / 'low.npz') as z:
        v, f, uv = z['v'], z['f'], z['uv'].astype(np.float64)
    uv[..., 1] = 1 - uv[..., 1]
    for _ in range(8):                                                # what stands a little in a way is laid down
        mid = v[f].mean(1)
        k = np.unique(f[(mid[:, 2] - D.at(D.H, mid) > 0.2) & (D.free(mid[:, :2], mid[:, 2] - 0.2) < -0.08)])
        if not len(k):
            break
        v[k, 2] = np.minimum(v[k, 2] - 0.05, D.at(D.H, v[k]) + 0.1)
    keep = ~in_the_way(D, v, f)
    keep[keep] = ~crumbs(v, f[keep])
    f, uv = f[keep], uv[keep]
    vn, mid = smooth_normals(v, f), v[f].mean(1)
    maps, done = np.zeros((SIDE, SIDE, 4), np.float32), np.zeros((SIDE, SIDE), np.uint8)
    for folder in sorted(p.parent for p in WORK.glob('tile_*/surface.npz')):
        x, y = map(float, folder.name.split('_')[1:])
        on = (mid[:, 0] >= x) & (mid[:, 0] < x + WIDE) & (mid[:, 1] >= y) & (mid[:, 1] < y + WIDE)
        if on.any():
            with np.load(folder / 'field.npz') as z, np.load(folder / 'surface.npz') as s:
                G, lo = z['G'].astype(np.float32), z['lo'].astype(np.float64)
                draw(maps, done, v, f[on], uv[on], vn, G, z['H'].astype(np.float32), gaussian_filter(G, 0.10 / CELL), gaussian_filter(G, 0.31 / CELL), plane_field(G.shape, lo, s['v'], s['n']), lo)
    iy, ix = distance_transform_edt(done == 0, return_distances=False, return_indices=True)       # the gaps between the pieces take the nearest texel, for the mips
    maps = maps[iy, ix]
    maps[..., :2] = maps[..., :2] * 0.5 + 0.5
    maps = np.clip(np.rint(maps * 255), 0, 255).astype(np.uint8)
    corners = np.concatenate([v[f].reshape(-1, 3), vn[f].reshape(-1, 3), uv.reshape(-1, 2)], 1)
    points, index = np.unique(np.round(corners, 5), axis=0, return_inverse=True)
    np.savez_compressed(ROOT / 'art' / 'rock_baked' / 'island.npz', positions=points[:, :3], normals=points[:, 3:6], uvs=points[:, 6:], indices=index.reshape(-1, 3).astype(np.uint32))
    sys.path[:0] = [str(ROOT / 'tools' / 'map')]
    from town import dds
    (ROOT / 'data' / 'rock' / 'normal.dds').write_bytes(dds.file_of(maps[..., :2]))
    (ROOT / 'data' / 'rock' / 'paint.dds').write_bytes(dds.file_of(maps[..., 2:]))
    print('rock baked: %d triangles, %d left out, %.0f%% of the map used' % (len(f), (~keep).sum(), 100 * (done > 0).mean()))


if __name__ == '__main__':
    main()
