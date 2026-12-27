"""Tests of the stalls of the fair and of the fish shop (docs/DESIGN.md 6.5; parts/stalls.py, parts/fish_shop.py), from the project root:
python -m unittest discover -s tools/map/tests"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from island import spec                                     # noqa: E402
from island.mesh import COLLIDER, Mesh, ROLES               # noqa: E402
from island.parts import fish_shop, stalls                  # noqa: E402
from island.solids import hut                               # noqa: E402

HEAD = 1.9              # metres over the floor: what hangs over a place where a body walks stays over this
EDGE = 2.6              # metres over the floor: the lowest edge of an awning before which a body walks
STEP = 0.45             # what is higher stops a body (3.7)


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
        shop = spec.HUT['shop']
        self.assertGreater(shop['awning'][3] - shop['scallop'], EDGE)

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


class FishShopTest(unittest.TestCase):
    def test_a_body_walks_under_the_awning_to_the_door(self):
        """The bench stops a body and leaves the steps of the door free; the cloth hangs over a head that stands on the step, and the wooden fish over one on the quay."""
        m = Mesh()
        fish_shop.fish_shop(m, np.random.default_rng(1))
        fish_shop.awning_whole(m)
        solid, drawn, _roles = split(m)
        p = solid.reshape(-1, 3)
        self.assertGreater(p[:, 2].max() - spec.QUAY_Z, STEP)
        step = hut.steps()[0]
        self.assertGreater(step.y0 - p[:, 1].max(), 0.5)
        d = drawn.reshape(-1, 3)
        over_step = d[(d[:, 0] > step.x0 + 0.1) & (d[:, 1] > step.y0 + 0.1) & (d[:, 1] < step.y1 - 0.1)]
        self.assertGreater(over_step[:, 2].min() - step.z1, HEAD)
        u, out, high, r = spec.HUT["shop"]["post"]
        post = np.array([hut.x(hut.HALF) + out, hut.y(0.0) + u])
        by_post = np.abs(d[:, :2] - post).max(axis=1) < r + 0.16                      # the mooring pile stands on the quay: it has a solid of its own
        self.assertGreater(high, 1.93 - spec.QUAY_Z + 0.1)                             # over the knot of awning_rope at the post (data/ties.tsv)
        over_quay = d[(d[:, 1] < hut.y(0.0) - 0.25) & ~by_post]
        self.assertGreater(over_quay[:, 2].min() - spec.QUAY_Z, HEAD)

    def test_the_awning_of_the_storm_night_is_torn_or_tied(self):
        """Two states in the storm night alone, each look within the 32 parts of the file; the pole of the torn one ends in the pane, and nothing low hangs over the door."""
        thing, = fish_shop.awning_things()
        self.assertEqual([(b[0], b[1]) for b in thing["boxes"]], [(0, "B"), (0, "B"), (1, "B"), (1, "B")])
        for b in thing["boxes"]:
            self.assertLessEqual(len(b[6]), 32)
            self.assertGreater(b[3][2] - b[4][2] - spec.QUAY_Z, HEAD)
        ends = {}
        for state, make in ((0, fish_shop._torn_parts), (1, fish_shop._whole_parts)):
            pole = next(p for look in make() for p in look if p[0] == 2 and p[2][0] == 0.10)
            _shape, c, (_a, _b, long), turn, tilt, _colour, _glow = pole
            d = np.array([-math.sin(turn) * math.sin(tilt), math.cos(turn) * math.sin(tilt), math.cos(tilt)]) * long / 2
            ends[state] = np.add(c, d)
            self.assertAlmostEqual(float(np.subtract(c, d)[2]), 0.0, places=6)
        _wall, mid, wide, sill, top = next(w for w in hut.hut_windows() if w[0] == "east")
        self.assertLess(abs(ends[0][0] - mid), wide / 2 + 0.1)
        self.assertTrue(sill < ends[0][2] + spec.QUAY_Z and 0.05 < ends[0][1] < spec.HUT["wall"] + 0.5)
        d0, d1 = spec.HUT["door"]
        for _shape, c, size, _turn, _tilt, _colour, _glow in sum(fish_shop._torn_parts(), []):
            if d0 < c[0] < d1 and c[1] > -0.2:
                self.assertGreater(c[2] - size[2] / 2, spec.HUT["floor"] - spec.QUAY_Z + spec.HUT["door_h"] - 0.05)

    def test_the_wind_cloth_tells_the_wind_of_its_hour(self):
        """It hangs at noon, and in the evening it is held out along the bearing that the game's wind has then; no hand uses it."""
        cloth = fish_shop.wind_cloth_thing()
        self.assertEqual(cloth["text"], "")
        reach = {b[1]: np.array(b[6][8][1]) for b in cloth["boxes"][:2]}
        self.assertLess(reach["noon"][2], -0.6)
        out = reach["evening+festival"]
        self.assertGreater(float(np.hypot(*out[:2])), 0.6)
        self.assertAlmostEqual(math.degrees(math.atan2(out[0], out[1])), fish_shop.EVENING[0], delta=8.0)

    def test_the_ring_is_within_reach_between_the_window_and_the_door(self):
        u, w = fish_shop.RING
        self.assertGreater(u, spec.HUT["shop"]["bench"][1] + 0.2)
        self.assertLess(u, spec.HUT["door"][0] - 0.2)
        self.assertLess(w, 2.6)


if __name__ == "__main__":
    unittest.main()
