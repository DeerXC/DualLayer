"""The ground as something to draw: the colour and the material of every cell, and its triangles.

A cell is two triangles split along its shorter diagonal. Level cells of one material (the quay, the squares, the roofs of the terraces, the sea bed) are merged into
rectangles, so the ground costs a fraction of its cells: the ground of the island is about half level.
"""
import numpy as np
from scipy.ndimage import gaussian_filter
from shapely import contains_xy
from shapely.geometry import LineString, box

from . import terrain as T
from .mesh import P, ROLE_ID, COLOUR_STEP

SQUARE_PAVED = box(3.5, -9.2, 26.5, -3.2)                 # the market square, paved
CHURCH_PAVED = ((-33.0, 4.0), 7.5)                         # the church square, paved: centre, radius
RING = 5.5                                                 # the ground is drawn this far out from the coast: there the sea bed is level (terrain.SEA_FLOOR)


def way_masks(t):
    """Cells under a stair and cells under paving, from the ways of the plan (and the squares)."""
    paved = np.zeros(t['Hc'].shape, bool); stairm = np.zeros(t['Hc'].shape, bool)
    for w in t['ways']:
        if w.get('underground'):
            continue
        ls = LineString(w['p']).buffer(w['w'] / 2 + 0.15)
        win = T.window(ls.bounds)
        (stairm if w['kind'] == 'stair' else paved)[win] |= contains_xy(ls, T.GX[win], T.GY[win])
    (cx, cy), r = CHURCH_PAVED
    paved |= contains_xy(SQUARE_PAVED, T.GX, T.GY) | (((T.GX - cx) ** 2 + (T.GY - cy) ** 2) < r * r) | t['quay']
    return paved, stairm


def colours(t, paved, stairm):
    """Colour in A, role and roughness k of every cell: grass and scrub, rock where steep, stone on the walls of the terraces, sand and tide rock at the sea, paving."""
    H = t['Hc']
    rng = np.random.default_rng(3)
    # The colour of a hillside changes over metres, not from cell to cell: the slope that says rock or grass is taken over 3 m (a rough slope alternated rock and grass cell by cell, which
    # was the patchwork), the blends are smoothstep, and the noises are of 1.2 to 2 m at the finest (they were 0.6 m, the size of a cell).
    gy, gx = np.gradient(gaussian_filter(H, 3.0), T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    nz = gaussian_filter(rng.standard_normal(H.shape), 7) * 6.0
    nz2 = gaussian_filter(rng.standard_normal(H.shape), 3.2) * 2.2
    fine = gaussian_filter(rng.standard_normal(H.shape), 4.5) * 8.0
    rk_t = np.clip((slope - 24) / 22, 0, 1)
    rocky = rk_t * rk_t * (3 - 2 * rk_t)
    gr = np.array(P['grass'])[None, None] * (1 + 0.12 * nz[..., None]) + np.array(P['scrub'])[None, None] * (0.25 * (1 + np.tanh(nz2[..., None])))
    gr = gr * (1 + 0.08 * nz2[..., None])
    strata = 0.5 + 0.28 * (0.5 * np.sin(H * 2.2 + nz * 1.1 + fine * 0.6))
    rk = (np.array((0.46, 0.38, 0.34))[None, None] * (1 - strata[..., None]) + np.array(P['rock'])[None, None] * 1.12 * strata[..., None]) * (1 + 0.12 * fine[..., None])
    cols = gr * (1 - rocky[..., None]) + rk * rocky[..., None]
    role = np.where(rocky > 0.5, ROLE_ID['rock'], ROLE_ID['grass']).astype(np.uint8)
    wall = t['terraced'] & (slope > 38)                                    # the risers of the terraces are dry-stone walls
    cols = np.where(wall[..., None], np.array(P['stone'])[None, None] * (0.86 + 0.06 * nz2[..., None]), cols); role[wall] = ROLE_ID['stone']

    def paint(mask, col, r, var):
        nonlocal cols
        cols = np.where(mask[..., None], np.array(col)[None, None] * (1 + var * nz2[..., None]), cols); role[mask] = ROLE_ID[r]
    paint(H < 0.9, P['tide'], 'sand', 0.1)
    paint(paved, P['pave'], 'paving', 0.05)
    paint(t['quay'], P['quay'], 'paving', 0.02)
    paint(stairm, tuple(np.array(P['stone']) * 1.05), 'stone', 0.0)
    kcell = np.ones(H.shape, np.float32)
    kcell[paved] = 0.92; kcell[stairm] = 0.94
    return cols, role, kcell


def _greedy_rects(mask, key):
    """Rectangles (i0, i1, j0, j1) covering mask, each of one key: runs along x, then grown along y while the run below is the same."""
    ny, nx = mask.shape
    used = ~mask.copy()
    rects = []
    for j in range(ny):
        i = 0
        row_used = used[j]
        while i < nx:
            if row_used[i]:
                i += 1; continue
            k = key[j, i]; i1 = i
            while i1 + 1 < nx and not row_used[i1 + 1] and key[j, i1 + 1] == k:
                i1 += 1
            j1 = j
            while j1 + 1 < ny and not used[j1 + 1, i:i1 + 1].any() and (key[j1 + 1, i:i1 + 1] == k).all():
                j1 += 1
            used[j:j1 + 1, i:i1 + 1] = True
            rects.append((i, i1, j, j1))
            i = i1 + 1
    return rects


def triangles(t, cols, role, kcell):
    """The ground as triangles for the cells within RING of land: (V, C, role, k, cell of each triangle). Level cells of one colour are merged."""
    H = t['Hc']
    near = (t['d_out'] < RING)[:-1, :-1] & ~t['hole'][:-1, :-1]      # (a cell is taken out when its first corner is: the mouth of the cave, the stairwell of the crypt)
    z00 = H[:-1, :-1]; z10 = H[:-1, 1:]; z11 = H[1:, 1:]; z01 = H[1:, :-1]
    level = near & (np.maximum.reduce([z00, z10, z11, z01]) - np.minimum.reduce([z00, z10, z11, z01]) < 1e-4)
    q = np.rint(cols[:-1, :-1] / COLOUR_STEP).astype(np.int64)
    key = ((q[..., 0] * 64 + q[..., 1]) * 64 + q[..., 2]) * 32 + role[:-1, :-1]
    key = key * 4096 + np.rint(z00 * 50).astype(np.int64) % 4096           # one key per colour, material and height
    V, C, Rr, K, cell = [], [], [], [], []
    for (i0, i1, j0, j1) in _greedy_rects(level, np.where(level, key, -1)):
        x0 = T.X0 + i0 * T.RES; x1 = T.X0 + (i1 + 1) * T.RES; y0 = T.Y0 + j0 * T.RES; y1 = T.Y0 + (j1 + 1) * T.RES
        z = float(H[j0, i0])
        a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
        for tri in ((a, b, c), (a, c, d)):
            V.append(tri); C.append(cols[j0, i0]); Rr.append(role[j0, i0]); K.append(kcell[j0, i0]); cell.append(j0 * T.NX + i0)
    iy, ix = np.nonzero(near & ~level)
    za = H[iy, ix]; zb = H[iy, ix + 1]; zc = H[iy + 1, ix + 1]; zd = H[iy + 1, ix]
    x0 = T.X0 + ix * T.RES; y0 = T.Y0 + iy * T.RES; x1 = x0 + T.RES; y1 = y0 + T.RES
    A = np.stack([x0, y0, za], 1); Bq = np.stack([x1, y0, zb], 1); Cq = np.stack([x1, y1, zc], 1); D = np.stack([x0, y1, zd], 1)
    split = np.abs(za - zc) < np.abs(zb - zd)
    t1 = np.where(split[:, None, None], np.stack([A, Bq, Cq], 1), np.stack([A, Bq, D], 1))
    t2 = np.where(split[:, None, None], np.stack([A, Cq, D], 1), np.stack([Bq, Cq, D], 1))
    flat_v = np.array(V, np.float32).reshape(-1, 3, 3)
    V_all = np.concatenate([flat_v, t1.astype(np.float32), t2.astype(np.float32)])
    C_all = np.concatenate([np.array(C, np.float32).reshape(-1, 3), cols[iy, ix], cols[iy, ix]]).astype(np.float32)
    R_all = np.concatenate([np.array(Rr, np.uint8), role[iy, ix], role[iy, ix]])
    K_all = np.concatenate([np.array(K, np.float32), kcell[iy, ix], kcell[iy, ix]]).astype(np.float32)
    cell_all = np.concatenate([np.array(cell, np.int64), iy * T.NX + ix, iy * T.NX + ix])
    return V_all, C_all, R_all, K_all, cell_all
