"""Tests of the check that nothing drawn hangs in the air (tools/map/island/afloat.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_afloat.py
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from island import afloat, spec, terrain as T  # noqa: E402

LOW = -100.0      # UNITS: metres: the ground of these tests, far under every piece


def box(x, y, z, sx, sy, sz):
    """The 12 triangles of a box with its least corner at (x, y, z) and sides sx, sy, sz."""
    c = np.array([[x + dx * sx, y + dy * sy, z + dz * sz] for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)])
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return c[np.array(faces)]


def scene(drawn, solids):
    """The arrays of world.objects that floating reads: the corners (index 0) and whether each triangle is a solid (index 6)."""
    tri = np.concatenate(drawn + solids)
    solid = [False] * sum(len(d) for d in drawn) + [True] * sum(len(s) for s in solids)
    return [tri.reshape(-1).tolist(), None, None, None, None, None, solid]


class Afloat(unittest.TestCase):
    def setUp(self):
        self.H = np.full(T.GX.shape, LOW)
        self.area = (T.X0, T.Y0, T.X1, T.Y1)
        self.z = spec.WATER_Z + 5.0                                  # over the water, so nothing counts as afloat on it

    def test_only_the_piece_that_touches_nothing_is_found(self):
        deck = box(0.0, 0.0, self.z, 4.0, 4.0, 0.2)                 # a solid deck
        on_deck = box(0.5, 0.5, self.z + 0.2, 0.3, 0.3, 0.5)        # a crate standing on it
        through = box(2.5, 2.5, self.z - 0.5, 0.1, 0.1, 1.5)        # a post through it
        hanging = box(10.0, 10.0, self.z + 3.0, 0.5, 0.5, 0.5)      # a box in the air
        found = afloat.floating(scene([on_deck, through, hanging], [deck]), self.H, self.area)
        self.assertEqual(len(found), 1)
        x, y, z, n = found[0]
        self.assertAlmostEqual(z, self.z + 3.0)
        self.assertEqual(n, 12)

    def test_a_piece_held_by_another_drawn_piece_is_held(self):
        post = box(0.0, 0.0, self.z, 0.2, 0.2, 2.0)                 # a post on nothing ...
        lamp = box(0.0, 0.0, self.z + 2.05, 0.2, 0.2, 0.2)          # ... and a lamp 5 cm over it: each holds the other
        self.assertEqual(afloat.floating(scene([post, lamp], []), self.H, self.area), [])

    def test_the_ground_and_the_water_hold(self):
        H = np.full(T.GX.shape, self.z - 0.1)                       # the ground 10 cm under the piece
        self.assertEqual(afloat.floating(scene([box(0.0, 0.0, self.z, 0.5, 0.5, 0.5)], []), H, self.area), [])
        boat = box(0.0, 0.0, spec.WATER_Z - 0.3, 2.0, 1.0, 0.8)     # its lowest point under the water's face
        self.assertEqual(afloat.floating(scene([boat], []), self.H, self.area), [])


if __name__ == "__main__":
    unittest.main()
