"""Tests of the stalls of the fair (docs/DESIGN.md 6.5; parts/stalls.py), from the project root:
python -m unittest discover -s tools/map/tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from island import spec                                     # noqa: E402
from island.mesh import COLLIDER, Mesh, ROLES               # noqa: E402
from island.parts import stalls                             # noqa: E402

HEAD = 1.9              # metres over the floor: what hangs over a place where a body walks stays over this
EDGE = 2.6              # metres over the floor: the lowest edge of an awning before which a body walks


def split(mesh):
    """The corners of the colliders and of what is drawn, and the roles of the drawn triangles."""
    tri = np.asarray(mesh.V, float).reshape(-1, 3, 3)
    solid = np.asarray(mesh.X) == COLLIDER
    return tri[solid], tri[~solid], [ROLES[r] for r in np.asarray(mesh.R)[~solid]]


class StallTest(unittest.TestCase):
    def test_no_awning_hangs_into_the_picture(self):
        """The front edge of every awning, its scallops with it, stays over the camera that follows a body along the counter."""
        s = spec.FAIR_STALL
        self.assertGreater(s['front'][1] - s['scallop'], EDGE)

    def stall(self, what, size=spec.QUAY_COUNTER, awning='red'):
        m = Mesh()
        stalls.fair_stall(m, 0.0, 0.0, 0.0, what, awning, np.random.default_rng(1), *size)
        return split(m)

    def test_a_body_meets_the_counter_and_the_stock_alone(self):
        """Two boxes are solid; whatever else is drawn under a head's height keeps to the ground between the posts and to the stock at the end."""
        s = spec.FAIR_STALL
        for what in stalls.GOODS:
            solid, drawn, _roles = self.stall(what)
            self.assertEqual(len(solid), 2 * 12, what)
            low = drawn.reshape(-1, 3)
            low = low[low[:, 2] < HEAD]
            self.assertGreater(low[:, 1].min(), s['front'][0] - 0.1, what)
            self.assertLess(low[:, 1].max(), s['back'][0] + 0.1, what)
            self.assertGreater(low[:, 0].min(), -0.5 * s['wide'] - 0.35, what)
            self.assertLess(low[:, 0].max(), s['stock'][0] + 0.5 * s['stock'][2] + 0.25, what)

    def test_the_goods_lie_on_the_counter_in_colour(self):
        """Over the counter each stall shows things (in the roles that may hold a clear colour), more than the bare boards of it."""
        for what in stalls.GOODS:
            _solid, drawn, roles = self.stall(what)
            middle = drawn.mean(axis=1)
            on = (middle[:, 2] > spec.QUAY_COUNTER[1] + 0.02) & (middle[:, 2] < HEAD) & (abs(middle[:, 1]) < 0.62) & (abs(middle[:, 0]) < 1.0)
            goods = sum(1 for k in np.where(on)[0] if roles[k] in ('trim', 'flower', 'foliage'))
            self.assertGreater(goods, 150, what)
            self.assertLess(len(drawn), 12000, what)

    def test_the_market_keeps_the_way_to_the_hall(self):
        """The stalls of the square stand clear of the axis of the hall and of the foot of the stall stair, each with goods and a colour of its own."""
        half = 0.5 * spec.FAIR_STALL['wide'] + 0.3
        for x, _y, what, awning, _foot in spec.SQUARE_STALLS:
            self.assertTrue(x + half < 11.5 or x - half > 17.4, (x, what))
            self.assertLess(x + half, 25.5, (x, what))
            self.assertIn(what, stalls.GOODS)
            self.assertIn(awning, stalls.COLOURS)
        self.assertEqual(len({row[2] for row in spec.SQUARE_STALLS}), len(spec.SQUARE_STALLS))


if __name__ == "__main__":
    unittest.main()
