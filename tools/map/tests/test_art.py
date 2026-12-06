"""Tests of the cooker of hand-made art (tools/map/town/art.py, docs/SLICE.md phase 2), from the project root:  python -m unittest discover -s tools/map/tests

They read the committed art of the slice (art/harbour_west.glb, written by tools/art/export.py) and the town it is cooked into: the moments and roles are
known, the triangles stand where the slice is, and the plan's solids of what the art replaces are colliders, never drawn.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dlt                                   # noqa: E402
from island import mesh as M, spec           # noqa: E402
from town import art, ROOT                   # noqa: E402


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.V, cls.C, cls.R, cls.W = art.piece(ROOT / spec.ART["harbour_west"]["glb"])

    def test_counts_and_moments(self):
        n = len(self.V)
        self.assertTrue(20000 < n < 80000, n)                                     # a slice of three buildings and the quay: no runaway subdivision
        self.assertEqual(len(self.C), n); self.assertEqual(len(self.R), n); self.assertEqual(len(self.W), n)
        self.assertTrue(set(np.unique(self.W)) <= {dlt.A, dlt.B, dlt.BOTH})
        self.assertIn(dlt.A, self.W)                                            # the arch and the stair are of A only

    def test_where_it_stands(self):
        lo, hi = self.V.reshape(-1, 3).min(0), self.V.reshape(-1, 3).max(0)       # the island's axes: x east, y north, z up
        self.assertTrue(lo[0] > -24 and hi[0] < -2, (lo, hi))
        self.assertTrue(lo[1] > -31 and hi[1] < -6, (lo, hi))
        self.assertTrue(lo[2] > -1 and hi[2] < 22, (lo, hi))

    def test_colours_and_roles(self):
        self.assertTrue(((self.C >= 0) & (self.C <= 1)).all())
        self.assertIn(M.ROLE_ID["plaster"], self.R)                              # the washes are painted by the game
        self.assertIn(M.ROLE_ID["lit"], self.R)                                  # the lamps' glass glows

    def test_unknown_role(self):
        with self.assertRaises(art.ArtError):
            art.role_of("marble")

    def test_collider_mode(self):
        m = M.Mesh()
        with m.collider():
            m.tri((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1))                        # solid: kept, as a collider
            with m.part("glass", False):
                m.tri((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1))                    # drawn only: left out
        m.tri((0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1))
        self.assertEqual(list(m.arrays()[6]), [M.COLLIDER, 1])


if __name__ == "__main__":
    unittest.main()
