"""The sculpted rock (docs/DESIGN.md 7.13): pieces shaped for one place by art/rock/NAME.py, with maps of their own for the normals, the paint and the sky they see. A piece takes the
place of the blocks of the skin (rockskin.py) that stand on the same ground, and is rock in every other way: a solid, kept clear of the ways, with plants on its ledges.
Which pieces there are: land.SCULPTED.
"""
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.ndimage import binary_closing

from .. import land as L
from .beds import at_grid

BAKED = Path(__file__).resolve().parents[4] / 'art' / 'rock_baked'


class Piece(NamedTuple):
    """A piece as it was baked, in the island's metres."""
    positions: np.ndarray    # (n, 3)
    normals: np.ndarray      # (n, 3)
    uvs: np.ndarray          # (n, 2) in the maps of the sculpted rock (data/rock)
    indices: np.ndarray      # (m, 3)


def pieces():
    """The pieces of land.SCULPTED."""
    out = []
    for name in L.SCULPTED['pieces']:
        with np.load(BAKED / (name + '.npz')) as z:
            out.append(Piece(z['positions'].astype(np.float64), z['normals'].astype(np.float64), z['uvs'], z['indices']))
    return out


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


def stands_on(rock):
    """The cells of the skin's lattice (rock.at, rock.top) that a sculpted piece stands on, as a set of (i, j)."""
    mid = rock.tris[rock.sculpted].mean(axis=1)[:, :2]
    return {tuple(c) for c in np.rint((mid - np.array(rock.at)) / L.ROCKSKIN['cell']).astype(int).tolist()}


def stones_beside(stones, rock):
    """The stones (x, y first) that no sculpted piece stands on: a round one that looked out of its face read as an eye."""
    under = stands_on(rock)
    return [s for s in stones if tuple(np.rint((np.array(s[:2]) - np.array(rock.at)) / L.ROCKSKIN['cell']).astype(int).tolist()) not in under]


def in_place(rock, H):
    """The Rock with the pieces in the place of the blocks on the same ground. Its `sculpted` marks their triangles, which come last."""
    cell = L.ROCKSKIN['cell']
    x, y = (rock.at[k] + np.arange(rock.top.shape[k]) * cell for k in (0, 1))
    ground = at_grid(H, *(v.ravel() for v in np.meshgrid(x, y, indexing='ij'))).reshape(rock.top.shape)
    for p in pieces():
        tris = p.positions[p.indices]
        top = tops(tris, rock.at, rock.top.shape, cell)
        covered = binary_closing(np.pad(top > -np.inf, 4), iterations=2)[4:-4, 4:-4]
        i, j = (np.clip(np.rint((rock.tris.mean(axis=1)[:, k] - rock.at[k]) / cell).astype(int), 0, rock.top.shape[k] - 1) for k in (0, 1))
        stay = ~covered[i, j] | rock.sculpted
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        m = len(tris)
        rock = rock._replace(tris=np.concatenate([rock.tris[stay], tris]), normals=np.concatenate([rock.normals[stay], n]), tones=np.concatenate([rock.tones[stay], np.ones(m)]),
                             green=np.concatenate([rock.green[stay], np.zeros(m, bool)]), sky=np.concatenate([rock.sky[stay], np.ones((m, 3))]),
                             sculpted=np.concatenate([rock.sculpted[stay], np.ones(m, bool)]),
                             top=np.where(covered, np.where(top > ground, top, -np.inf), rock.top))
    return rock
