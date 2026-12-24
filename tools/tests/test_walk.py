"""Tests of the walk's stations (tools/walk.py), on a made-up way and houses: no island is built. From the project root:
python -m unittest discover -s tools/tests
"""
import os
import sys
import unittest

import numpy as np
from shapely.geometry import box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import walk  # noqa: E402


class Stations(unittest.TestCase):
    """One way 10 m long along +x, one station at its middle (5, 0); a house is a 1 m box round a point."""

    def run_with(self, houses):
        way = dict(id="w", p=np.array([[0.0, 0.0], [10.0, 0.0]]), z=np.array([0.0, 0.0]))
        blds = [dict(poly=box(hx - 0.5, hy - 0.5, hx + 0.5, hy + 0.5)) for hx, hy in houses]
        return walk.stations(dict(ways=[way]), blds, every=10.0)

    def test_the_arm_reads_the_far_end(self):
        self.assertGreater(walk.BEHIND, 0.0)
        self.assertEqual(walk.camera_arm("[camera]\nfar_distance = 6   # x\n[other]\nfar_distance = 9\n"), 6.0)

    def test_open_both_ways_faces_along_the_way(self):
        rows = self.run_with([])
        self.assertEqual(len(rows), 2)                          # one station, in both moments
        self.assertAlmostEqual(rows[0][6], np.pi / 2)            # facing +x

    def test_a_house_behind_turns_the_body(self):
        rows = self.run_with([(5.0 - walk.BEHIND, 0.0)])
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0][6], -np.pi / 2)           # facing -x, the arm toward the open side

    def test_houses_both_ways_leave_it_out(self):
        self.assertEqual(self.run_with([(5.0 - walk.BEHIND, 0.0), (5.0 + walk.BEHIND, 0.0)]), [])


if __name__ == "__main__":
    unittest.main()
