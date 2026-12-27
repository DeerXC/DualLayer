"""Tests of the grass (DESIGN 6.13, island/parts/grass.py), from the project root:  python -m unittest discover -s tools/map/tests

They hold what the placement must keep: the same island gives the same tufts, a change of the ground moves only the tufts near it, no tuft stands on a way, in a house, before a
door or on a find, the first tufts of a square are spread over it, and the town file is read back as it was written and refuses what the game would refuse.
"""
import os
import sys
import unittest

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dlt  # noqa: E402
import kept  # noqa: E402
from island import land, spec, terrain  # noqa: E402
from island.parts import grass  # noqa: E402
from town import tufts as rows  # noqa: E402

DOOR = (42.0, 14.0, 0.0, 1.0)                                                 # a door in the middle of the olive terrace, where grass would stand


class GrassTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t, cls.blds = kept.world()
        cls.things = np.zeros((0, 3, 3))
        cls.g = cls.grown(cls.t)

    @staticmethod
    def heights(H):
        """The grid of heights as triangles, on land: the drawn ground of an island whose squares are not merged."""
        j, i = np.nonzero(H[:-1, :-1] > 0.5)
        x, y = terrain.X0 + i * terrain.RES, terrain.Y0 + j * terrain.RES
        r = terrain.RES
        a, b, c, d = (np.stack([x + dx * r, y + dy * r, H[j + dy, i + dx]], axis=1) for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1)))
        return np.concatenate([np.stack([a, b, c], axis=1), np.stack([a, c, d], axis=1)])

    @classmethod
    def grown(cls, t, doors=()):
        """The tufts of the ground (those of the square's joints stand apart: `wild`)."""
        g = grass.tufts(t, cls.blds, cls.heights(t["Hc"]), cls.things, doors)
        return grass.Tufts(*(a[~g.wild] for a in g))

    def test_the_same_island_gives_the_same_grass(self):
        again = self.grown(self.t)
        self.assertTrue(all(np.array_equal(a, b) for a, b in zip(self.g, again)))
        self.assertTrue(5000 < len(again.foot) < 16000, len(again.foot))        # the budget of DESIGN 6.13

    def test_the_grass_far_from_a_change_of_the_ground_stays(self):
        px, py = 40.0, 9.0
        t2 = dict(self.t)
        t2["Hc"] = self.t["Hc"].copy()
        t2["Hc"][(np.abs(terrain.GX - px) < 1.5) & (np.abs(terrain.GY - py) < 1.5)] += 1.0

        def far(g):
            m = np.hypot(g.foot[:, 0] - px, g.foot[:, 1] - py) > 12.0
            return g.foot[m]
        self.assertTrue(np.array_equal(far(self.g), far(self.grown(t2))))

    def test_no_tuft_stands_where_someone_walks_or_looks(self):
        """Clear of the paved ways to their edge, of the stairs of the hills but for their rims (on earth and sand the map of kinds says where grass is), of the houses, of a door's ground and of the finds."""
        g = land.GRASS
        p = self.g.foot[:, :2]
        soft = land.GROUND["earth"] + land.GROUND["lanes"]
        ways = unary_union([LineString(w["p"]).buffer(w["w"] / 2 - (g["into_earth"] if w["id"] in soft else 0.0) - 0.001)
                            for w in self.t["ways"] if w["id"] not in soft or w["kind"] == "stair"])
        off = ~self.g.bed
        self.assertFalse(shapely.contains_xy(ways, p[off, 0], p[off, 1]).any())
        self.assertFalse(shapely.contains_xy(unary_union([b["poly"] for b in self.blds]), p[:, 0], p[:, 1]).any())
        self.assertFalse(shapely.contains_xy(unary_union([Point(*f.xy).buffer(g["find"] - 0.05) for f in self.t["finds"]]), p[:, 0], p[:, 1]).any())
        # nor in the lighthouse, no house of the plan
        self.assertGreater(float(np.hypot(*(p - spec.LIGHTHOUSE).T).min()), spec.LIGHT["r0"])
        x, y, _nx, _ny = DOOR

        def before(q):
            return int(((np.abs(q[:, 0] - x) < g["door"]["wide"] / 2 - 0.01) & (q[:, 1] > y) & (q[:, 1] < y + g["door"]["deep"] - 0.01)).sum())
        self.assertGreater(before(p), 0)
        self.assertEqual(before(self.grown(self.t, (DOOR,)).foot[:, :2]), 0)

    def test_the_rim_of_the_church_square_has_tufts(self):
        """Tufts stand along the edge of the church square's paving (land.GRASS rim_of), level with it and never out on it, with gaps between their clumps."""
        (cx, cy), r = land.PAVED["church"]
        away = np.hypot(self.g.foot[:, 0] - cx, self.g.foot[:, 1] - cy)
        rim = self.g.bed & (np.abs(self.g.foot[:, 2] - spec.CHURCH_Z) < 0.001) & (away < r + 0.5)
        self.assertGreater(int(rim.sum()), 60)
        self.assertGreater(away[rim].min(), r - 0.5)
        turn = np.sort(np.arctan2(self.g.foot[rim, 1] - cy, self.g.foot[rim, 0] - cx))
        self.assertGreater(np.diff(turn).max() * r, 1.0)

    def test_a_thing_on_the_ground_keeps_the_grass_off(self):
        x, y = DOOR[:2]
        z = float(terrain.height_at(self.t["Hc"], x, y))
        slab = np.array([[(x - 1, y - 1, z + 0.2), (x + 1, y - 1, z + 0.2), (x + 1, y + 1, z + 0.2)], [(x - 1, y - 1, z + 0.2), (x + 1, y + 1, z + 0.2), (x - 1, y + 1, z + 0.2)]])
        g = grass.tufts(self.t, self.blds, self.heights(self.t["Hc"]), slab)
        self.assertGreater(int((np.abs(self.g.foot[:, :2] - (x, y)).max(axis=1) < 0.9).sum()), 0)
        self.assertEqual(int((np.abs(g.foot[:, :2] - (x, y)).max(axis=1) < 0.9).sum()), 0)

    def test_the_first_tufts_of_a_square_are_spread_over_it(self):
        """The first 40 percent by order, which a far square is drawn with, leave no hole: from each tuft one of them is near."""
        first = self.g.foot[self.g.order < 0.4][:, :2]
        away = shapely.distance(shapely.points(self.g.foot[:, :2]), shapely.multipoints(first))
        self.assertLess(float(np.percentile(away, 95)), 0.75)

    def test_the_file_is_read_as_written(self):
        squares, tufts = rows.grass_of(self.g)
        self.assertEqual(int(squares.sum()), len(tufts))
        at = np.repeat(np.arange(len(squares)), squares)
        self.assertTrue((np.diff(tufts["order"].astype(int))[np.diff(at) == 0] >= 0).all())
        self.assertTrue(np.allclose(tufts["foot"][:, [0, 2, 1]], self.g.foot, atol=1e-4))
        self.assertTrue(np.array_equal((tufts["seed"] & dlt.GRASS_BED) != 0, self.g.bed))


if __name__ == "__main__":
    unittest.main()
