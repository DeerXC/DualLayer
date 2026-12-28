"""Tests of the room for the rock beside a way (tools/map/island/parts/setback.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_setback.py
"""
import os
import sys
import unittest

import numpy as np
from shapely.geometry import box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from island import land as L, terrain as T  # noqa: E402
from island.parts import rockskin, setback  # noqa: E402

EDGE = 1.0      # the lane lies between -EDGE and EDGE; the cliff begins at the next point of the grid


def world(high, other=0.0):
    """A lane along y at x 0 with a cliff `high` m high right beside it, and on its other side ground at `other`. No box that is left as it is lies at y over 60."""
    H = np.where(T.GX > EDGE, high, np.where(T.GX < -EDGE, other, 0.0))
    none = np.zeros(H.shape, bool)
    t = {k: none for k in ('quay', 'flights', 'stairm', 'terraced', 'hole', 'kept', 'paved', 'footprint')}
    return dict(t, Hc=H, lane=np.abs(T.GX) <= EDGE, land=~none, cut_walls=[], ways=[])


def row(t, y=30.0):
    """The ground along x at y."""
    return T.GX[0], t['Hc'][T.cell(0.0, y)[0]]


class SetBack(unittest.TestCase):
    def test_a_cliff_at_the_edge_of_a_way_goes_back(self):
        t = world(1.5 * L.BANKS['most'])
        setback.cut_back(t, [])
        x, h = row(t)
        self.assertEqual(h[(x > EDGE) & (x <= L.SETBACK['back'])].max(), 0.0)
        self.assertEqual(h[x > EDGE + L.SETBACK['back'] + T.RES].min(), 1.5 * L.BANKS['most'])

    def test_a_low_bank_stays(self):
        t = world(0.8 * L.BANKS['most'])
        before = t['Hc'].copy()
        setback.cut_back(t, [])
        np.testing.assert_array_equal(t['Hc'], before)

    def test_the_ground_that_bears_a_way_stays(self):
        t = world(0.0, other=-2.0 * L.BANKS['most'])
        before = t['Hc'].copy()
        setback.cut_back(t, [])
        np.testing.assert_array_equal(t['Hc'], before)

    def test_a_house_keeps_its_lowest_ground(self):
        t = world(1.5 * L.BANKS['most'])
        house = dict(poly=box(1.2, 28.0, 5.0, 32.0))
        t['footprint'] = (T.GX > 1.2) & (T.GX < 5.0) & (T.GY > 28.0) & (T.GY < 32.0)
        setback.cut_back(t, [house])
        self.assertEqual(house['low'], 1.5 * L.BANKS['most'])
        x, h = row(t)
        self.assertEqual(h[(x > EDGE) & (x <= L.SETBACK['back'])].max(), 0.0)      # the cliff goes back under the house


class Chances(unittest.TestCase):
    def test_a_place_keeps_its_chances(self):
        a, b, c = (rockskin.chance_at(1, 3, p).random() for p in ((10.1, 5.0), (10.2, 5.1), (30.0, 5.0)))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)


if __name__ == "__main__":
    unittest.main()
