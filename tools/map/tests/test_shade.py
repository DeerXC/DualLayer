"""The normals and the shade of a thing that code makes (island/shade.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

from island import shade  # noqa: E402
from island.mesh import Mesh  # noqa: E402

RAYS = dict(cell=0.07, lattices=4, rays=40, steps=(0.0, 0.08, 0.18, 0.32, 0.5, 0.75, 1.1, 1.6), off=0.13, down=0.35, strength=0.85)


def of(mesh):
    return np.array(mesh.V, float)


class ShadeTest(unittest.TestCase):
    def test_a_tube_is_lit_round(self):
        """The normals of a pipe of 12 sides point away from its middle line, not along its flats."""
        m = Mesh()
        m.cyl((0.0, 0.0), 1.0, 1.0, 0.0, 2.0, (1, 1, 1), n=12, cap=False)
        tris = of(m)
        n = shade.smooth_normals(tris, 47.0)
        away = tris * (1.0, 1.0, 0.0)
        self.assertGreater((n * away).sum(-1).min(), 0.98)

    def test_the_edges_of_a_box_stay_sharp(self):
        m = Mesh()
        m.box((0.0, 0.0, 0.0), (1.0, 2.0, 3.0), 0.0, (1, 1, 1))
        n = shade.smooth_normals(of(m), 47.0)
        self.assertTrue(np.allclose(np.sort(np.abs(n), axis=-1), (0.0, 0.0, 1.0)))

    def test_a_corner_is_darker_than_the_open(self):
        """A floor sees all of the sky far from a wall, less of it at its foot; no shade leaves 0 .. 1."""
        m = Mesh()
        for x in np.arange(0.0, 6.0, 0.5):
            m.quad((x, 0, 0), (x + 0.5, 0, 0), (x + 0.5, 4, 0), (x, 4, 0), (1, 1, 1))
        m.quad((0, 0, 0), (0, 4, 0), (0, 4, 3), (0, 0, 3), (1, 1, 1))
        tris = of(m)
        seen = shade.own_shade(tris, shade.smooth_normals(tris, 47.0), RAYS)
        self.assertTrue((seen >= 0.0).all() and (seen <= 1.0).all())
        floor = np.arange(len(tris)) < len(tris) - 2
        x = tris[..., 0]
        self.assertGreater(seen[floor][x[floor] > 4.0].min(), 0.97)
        self.assertLess(seen[floor][x[floor] == 0.0].max(), 0.85)


if __name__ == "__main__":
    unittest.main()
