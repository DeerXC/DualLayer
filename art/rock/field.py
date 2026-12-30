"""Step 2a: the rock of one tile as a field: G[i, j, k] is how far a point of the lattice lies from the stone, under 0 inside it. A field joins blocks without a seam and lets the whole be
worn at once: where it lies over its own mean the stone stands out, which is where an edge is."""
import numba as nb
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates

from common import CELL, PAD, WIDE, unit

SEED = 5
ROUND = 0.09          # metres: the radius of a block's edges
JOIN = 0.05           # metres: over how much two blocks run into each other
THIN = 0.28           # metres: half the least thickness of stone that stands free of the ground
SHRED = 0.25          # metres: a piece of cover that joins no other and stands nowhere higher than this over the ground is left out
CORNER = 0.14         # metres: how much more of a corner stays than a ball of the radius THIN reaches


@nb.njit
def chance(a, b, c, k):
    """A number 0 .. 1 of whole numbers."""
    n = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (k * 2654435761)
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


@nb.njit(parallel=True, fastmath=True)
def facets(shape, lo, size, slope, seed):
    """Broken faces that meet in small steps: every point belongs to the nearest of scattered middles, `size` m apart, and each middle has a plane of its own."""
    out = np.zeros(shape, np.float32)
    for i in nb.prange(shape[0]):
        for j in range(shape[1]):
            for k in range(shape[2]):
                x, y, z = (lo[0] + i * CELL) / size, (lo[1] + j * CELL) / size, (lo[2] + k * CELL) / (size * 1.15)
                a, b, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
                d1 = d2 = 99.0
                v1 = v2 = 0.0
                for u in (-1, 0, 1):
                    for v in (-1, 0, 1):
                        for w in (-1, 0, 1):
                            A, B, C = a + u, b + v, c + w
                            dx, dy, dz = x - A - chance(A, B, C, 1 + seed), y - B - chance(A, B, C, 2 + seed), z - C - chance(A, B, C, 3 + seed)
                            d = dx * dx + dy * dy + dz * dz
                            if d < d2:
                                lean = (chance(A, B, C, 4 + seed) - 0.5) * dx + (chance(A, B, C, 5 + seed) - 0.5) * dy + (chance(A, B, C, 6 + seed) - 0.5) * dz
                                value = lean * 2 * slope * size + (chance(A, B, C, 7 + seed) - 0.5) * slope * size * 0.6
                                if d < d1:
                                    d2, v2 = d1, v1
                                    d1, v1 = d, value
                                else:
                                    d2, v2 = d, value
                edge = min((np.sqrt(d2) - np.sqrt(d1)) / 0.03, 1.0)          # a step between two planes is 3 cm wide, not a cut
                out[i, j, k] = v1 * (0.5 + 0.5 * edge) + v2 * (0.5 - 0.5 * edge)
    return out


@nb.njit(parallel=True, fastmath=True)
def noise(shape, lo, wave, seed):
    """Smooth noise, -1 .. 1, by the place on the island, so that two tiles agree."""
    out = np.zeros(shape, np.float32)
    for i in nb.prange(shape[0]):
        for j in range(shape[1]):
            for k in range(shape[2]):
                x, y, z = (lo[0] + i * CELL) / wave, (lo[1] + j * CELL) / wave, (lo[2] + k * CELL) / wave
                a, b, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
                x, y, z = x - a, y - b, z - c
                x, y, z = x * x * (3 - 2 * x), y * y * (3 - 2 * y), z * z * (3 - 2 * z)
                r = 0.0
                for u in (0, 1):
                    for v in (0, 1):
                        for w in (0, 1):
                            r += (2.0 * chance(a + u, b + v, c + w, seed) - 1.0) * (x if u else 1 - x) * (y if v else 1 - y) * (z if w else 1 - z)
                out[i, j, k] = r
    return out


class Tile:
    """The lattice of the tile whose south-west corner is (x, y)."""

    def __init__(self, D, x, y):
        b = D.blocks
        self.blocks = b[(abs(b[:, 0] - x - WIDE / 2) < WIDE / 2 + PAD + 2) & (abs(b[:, 1] - y - WIDE / 2) < WIDE / 2 + PAD + 2)]
        self.x, self.y = x, y
        self.lo = np.array([x - PAD, y - PAD, np.floor(self.blocks[:, 4].min())])
        self.hi = np.array([x + WIDE + PAD, y + WIDE + PAD, np.ceil(self.blocks[:, 5].max() + 1.5)])
        self.shape = tuple(np.rint((self.hi - self.lo) / CELL).astype(int) + 1)
        self.axes = [(self.lo[d] + np.arange(self.shape[d]) * CELL).astype(np.float32) for d in range(3)]


def add_block(G, tile, row):
    """One block into the field: a box with round edges, its two upright corners and its brow broken off."""
    fx, fy, ox, oy, bottom, top, long, deep, lean, tilt, seed = row
    high = top - bottom
    out = np.array([ox, oy, 0.0])
    middle = np.array([fx, fy, (top + bottom) / 2]) - out * deep / 2
    far = np.hypot(long, deep) / 2 + high * 0.5 + 0.4
    lo, hi = np.r_[middle[:2] - far, bottom - 0.8], np.r_[middle[:2] + far, top + 0.8]
    a = np.maximum(np.floor((lo - tile.lo) / CELL).astype(int), 0)
    b = np.minimum(np.ceil((hi - tile.lo) / CELL).astype(int) + 1, tile.shape)
    if (b <= a).any():
        return
    rng = np.random.default_rng(int(seed))
    up = np.array([0.0, 0.0, 1.0])                                    # its own axes: along the front, out of it, up
    along = np.array([-oy, ox, 0.0])
    front = out * np.cos(np.radians(lean)) + up * np.sin(np.radians(lean))
    above = np.cross(along, front)
    above *= np.sign(above[2])
    c, s = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
    along, above = along * c + above * s, above * c - along * s
    at = np.s_[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
    x, y, z = (tile.axes[d][a[d]:b[d]] - middle[d] for d in range(3))
    p = [((q[0] * x)[:, None, None] + (q[1] * y)[None, :, None] + (q[2] * z)[None, None, :]).astype(np.float32) for q in (along, front, above)]
    size = np.array([long, deep, high])
    q = [np.abs(p[d]) - size[d] / 2 + ROUND for d in range(3)]
    f = np.sqrt(sum(np.maximum(e, 0) ** 2 for e in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - ROUND
    big = np.clip(high - 1.0, 0.8, 1.8) / 1.2                         # a large block has lost larger corners
    for sign in (-1, 1):
        m = unit((sign * rng.uniform(0.5, 1), rng.uniform(0.6, 1), rng.uniform(-0.1, 0.35)))
        f = np.maximum(f, p[0] * m[0] + p[1] * m[1] + p[2] * m[2] - (abs(m) * size / 2).sum() + rng.uniform(0.10, 0.38) * big)
    m = unit((rng.uniform(-0.3, 0.3), rng.uniform(0.4, 1), 1))
    f = np.maximum(f, p[0] * m[0] + p[1] * m[1] + p[2] * m[2] - (abs(m) * np.array([0, deep, high]) / 2).sum() + rng.uniform(0.16, 0.42) * big)
    g = G[at]
    h = np.clip(JOIN - np.abs(g - f), 0, None) / JOIN                 # the smooth least of the two (polynomial)
    G[at] = np.minimum(g, f) - h * h * JOIN * 0.25


def field_of(D, tile):
    """(G, H): the field of a tile and the ground on its lattice."""
    G = np.full(tile.shape, 9.0, np.float32)
    for row in tile.blocks:
        add_block(G, tile, row)
    z = tile.axes[2][None, None, :]
    A, B = np.meshgrid(*D.grid(*(tile.lo[d] + np.arange(tile.shape[d]) * CELL for d in (0, 1))))          # its rows and columns of the grid
    on = lambda a: map_coordinates(a.astype(np.float32), (A, B), order=1)
    H = map_coordinates(D.H, (A, B), order=1).astype(np.float32)
    smooth = gaussian_filter(H, 0.2 / CELL)
    fall = np.hypot(*np.gradient(smooth, CELL))
    degrees, over = np.degrees(np.arctan(fall)), (z - smooth[:, :, None]) / np.sqrt(1 + fall ** 2)[:, :, None]
    # the steep ground itself, a hand thicker, where no block stands before it; it thins out toward ground that is no rock
    near = distance_transform_edt((G > 0.1).all(2) & ~(on(D.steep) > 0.5)) * CELL
    inner = np.clip(np.minimum(distance_transform_edt(on(D.may) > 0.5) * CELL / 0.5, (1.3 - near) / 0.6), 0, 1)
    thick = 0.17 * np.clip((degrees - 38) / 10, 0, 1) * inner - 0.10
    core = np.maximum(over - thick[:, :, None] + facets(tile.shape, tile.lo, 1.1, 0.30, SEED + 21), G - 0.9)
    core[inner <= 0] = 9.0
    G = np.minimum(G, core)
    G = G + facets(tile.shape, tile.lo, 2.2, 0.12, SEED + 4) + facets(tile.shape, tile.lo, 1.00, 0.085, SEED)
    # worn: an edge is rounded, by chance more, and the stone near it is broken small; a wide face stays whole
    edge = np.clip(gaussian_filter(G, 0.11 / CELL) - G, 0, None)
    G = G + edge * (0.7 + 1.3 * np.clip(noise(tile.shape, tile.lo, 0.42, SEED + 30) * 1.6, 0, 1)) + 0.02 * noise(tile.shape, tile.lo, 0.17, SEED + 31) * np.clip(edge / 0.03, 0, 1)
    G = G + facets(tile.shape, tile.lo, 0.40, 0.08, SEED + 9) * np.clip(gaussian_filter(edge, 0.08 / CELL) / 0.02, 0, 1)
    room = room_of(D, tile, A, B)
    G = np.maximum(G, 0.05 - room)                                   # kept off the ways and the houses
    G = np.maximum(G, waste(G, over < 0.0))
    # the strip between the rock and the edge of a way, too narrow for a block, is covered thinly
    strip = over - (0.17 * np.clip((degrees - 40) / 8, 0, 1) - 0.10)[:, :, None] + 0.13 * np.clip(-room / 0.05, 0, 1)
    strip[inner <= 0] = 9.0
    beside = gaussian_filter((G < 0.05).astype(np.float32), (0.48 / CELL, 0.48 / CELL, 0.32 / CELL)) > 0.02
    G = np.where(beside, np.minimum(G, strip), G)
    return np.where(shreds(G, z < H[:, :, None]), np.maximum(G, 0.05), G), H


def edge_of(shape):
    """The border of the lattice: what leaves it may be held by the next tile."""
    border = np.ones(shape, bool)
    border[1:-1, 1:-1, 1:-1] = False
    return border


def shreds(G, ground):
    """The thin patches that lie by themselves on the bare rock of the ground, which the shader paints: their torn rims read as spikes."""
    piece, n = label((G < 0.0) & ~ground)
    high = np.zeros(n + 1)
    np.maximum.at(high, piece.ravel(), (distance_transform_edt(~ground) * CELL).ravel())
    high[np.unique(piece[edge_of(G.shape)])] = 9.0
    return (piece > 0) & (high[piece] < SHRED)


def waste(G, ground):
    """Over 0 where what the clearance left of a block is no rock any more: a post, a fin or a disc, or a piece that hangs on nothing. It is what no ball of the radius THIN
    inside the stone reaches (a morphological opening); the ground counts as stone, so a thin cover on it stays."""
    kept = distance_transform_edt((G < 0.0) | ground) * CELL > THIN
    if not kept.any():
        return np.full(G.shape, 0.05, np.float32)
    lost = (distance_transform_edt(~kept) * CELL - THIN - CORNER).astype(np.float32)
    piece, _ = label((np.maximum(G, lost) < 0.0) | ground)
    held = np.unique(piece[ground | edge_of(G.shape)])
    return np.where((piece > 0) & ~np.isin(piece, held), 0.05, lost)


def room_of(D, tile, A, B):
    """The clearance on the lattice. It is known by storeys; the one 0.25 m further down counts too, so its limit reaches up to the edge."""
    k = np.clip(np.ceil((tile.lo[2] + np.arange(tile.shape[2]) * CELL - D.low) / D.step), 0, len(D.clear) - 1).astype(int)
    level = {n: map_coordinates(D.clear[n], (A, B), order=1).astype(np.float32) for n in np.unique(k)}
    down = np.maximum(np.arange(tile.shape[2]) - round(0.25 / CELL), 0)
    room = np.stack([np.minimum(level[k[i]], level[k[down[i]]]) for i in range(tile.shape[2])], 2)
    return np.minimum(gaussian_filter(room, (2, 2, 5)), room + 0.04)
