"""The rock of the cliffs (docs/DESIGN.md 7.13) as the island stands on it: one mesh that art/rock/make.py shaped and baked, with maps of its own for the normals, the paint and the sky it
sees (data/rock). It is a solid, keeps clear of the ways (clearance.py), and has plants on its ledges. The numbers are land.ROCK.
"""
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .. import land as L
from .beds import at_grid

BAKED = Path(__file__).resolve().parents[4] / 'art' / 'rock_baked' / 'island.npz'


class Rock(NamedTuple):
    """The rock as it is drawn and stood on, in the island's metres."""
    positions: np.ndarray    # (n, 3)
    normals: np.ndarray      # (n, 3)
    uvs: np.ndarray          # (n, 2) in the maps of the rock
    indices: np.ndarray      # (m, 3)
    top: np.ndarray          # [i, j] the height of the rock over the points of a lattice in plan, -inf where there is none
    at: tuple                # (x, y) of top[0, 0]

    @property
    def tris(self):
        return self.positions[self.indices]

    def cells(self, x, y):
        """The points of the lattice nearest to x, y."""
        return tuple(np.rint((np.asarray(v, float) - o) / L.ROCK['cell']).astype(int) for v, o in zip((x, y), self.at))

    def height(self, x, y):
        """The top of the rock at the nearest point of the lattice, -inf where there is none."""
        i, j = self.cells(x, y)
        on = (i >= 0) & (j >= 0) & (i < self.top.shape[0]) & (j < self.top.shape[1])
        return np.where(on, self.top[np.clip(i, 0, self.top.shape[0] - 1), np.clip(j, 0, self.top.shape[1] - 1)], -np.inf)


def tops(tris, at, shape, cell):
    """The highest point of the triangles over each point of a lattice in plan, -inf where there is none."""
    out = np.full(shape, -np.inf)
    flat = (tris[..., :2] - np.array(at)) / cell
    for t, z in zip(flat, tris[..., 2]):
        (ax, ay), (bx, by), (cx, cy) = t
        det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9:
            continue
        i, j = np.meshgrid(np.arange(max(0, int(np.ceil(t[:, 0].min()))), min(shape[0], int(t[:, 0].max()) + 1)),
                           np.arange(max(0, int(np.ceil(t[:, 1].min()))), min(shape[1], int(t[:, 1].max()) + 1)), indexing='ij')
        b = ((i - ax) * (cy - ay) - (cx - ax) * (j - ay)) / det
        c = ((bx - ax) * (j - ay) - (i - ax) * (by - ay)) / det
        on = (b >= -1e-9) & (c >= -1e-9) & (b + c <= 1 + 1e-9)
        out[i[on], j[on]] = np.maximum(out[i[on], j[on]], (z[0] + b * (z[1] - z[0]) + c * (z[2] - z[0]))[on])
    return out


def stones_beside(stones, rock):
    """The stones (x, y first) that do not lie in the rock: a round one that looked out of its face read as an eye."""
    under = set(zip(*(k.tolist() for k in rock.cells(*rock.tris.mean(axis=1)[:, :2].T))))
    return [s for s in stones if tuple(int(k) for k in rock.cells(*s[:2])) not in under]


def rock_of(H):
    """The rock of the island (Rock) on the ground H."""
    with np.load(BAKED) as z:
        positions, normals, uvs, indices = z['positions'].astype(np.float64), z['normals'].astype(np.float64), z['uvs'], z['indices']
    cell = L.ROCK['cell']
    low = np.floor(positions[:, :2].min(axis=0) / cell).astype(int) - 2
    shape = tuple(np.ceil(positions[:, :2].max(axis=0) / cell).astype(int) + 3 - low)
    at = tuple((low * cell).tolist())
    top = tops(positions[indices], at, shape, cell)
    x, y = np.meshgrid(at[0] + np.arange(shape[0]) * cell, at[1] + np.arange(shape[1]) * cell, indexing='ij')
    ground = at_grid(H, x.ravel(), y.ravel()).reshape(shape)
    return Rock(positions, normals, uvs, indices, np.where(top > ground, top, -np.inf), at)          # (under the ground it is no rock to stand on)
