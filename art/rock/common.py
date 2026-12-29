"""What the steps of the island's rock share: where the files lie, the plan they read, the numbers of the lattice."""
import pickle
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'build' / 'art' / 'rock'      # what is made on the way (not in git)
CELL = 0.05                                 # metres: a cell of the lattice that the rock is shaped on
WIDE = 12.0                                 # metres: a tile of the island, shaped by itself
PAD = 2.0                                   # metres: how far its lattice goes on past its sides, so that two tiles agree along the seam


class Plan:
    """The island as plan.py left it: the ground H, the masks of the grid, the blocks, and how far the rock keeps off (Clearance)."""

    def __init__(self):
        with open(WORK / 'plan.pkl', 'rb') as f:
            self.__dict__.update(pickle.load(f))

    def grid(self, x, y):
        """The places x, y (metres) in the rows and columns of the grid."""
        return (y - self.Y0) / self.RES, (x - self.X0) / self.RES

    def at(self, field, p):
        """A field of the grid at the points p (n, 2)."""
        return map_coordinates(field, self.grid(p[:, 0], p[:, 1]), order=1, mode='nearest')

    def free(self, p, z):
        """The metres from the points p at the heights z to what the rock keeps off, under 0 inside it (parts/clearance.py)."""
        k = np.clip(np.ceil((z - self.low) / self.step), 0, len(self.clear) - 1)
        return map_coordinates(self.clear, (np.broadcast_to(k, len(p)), *self.grid(p[:, 0], p[:, 1])), order=1, mode='nearest')


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def areas(v, f):
    return 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)


def used(v, f):
    """The points that the triangles f use, and f in their numbers."""
    keep, f = np.unique(f, return_inverse=True)
    return keep, f.reshape(-1, 3)
