"""Tests of what hangs in the wind (docs/DESIGN.md 6.13; Mesh.hung, dlt.py hang), from the project root: python -m unittest discover -s tools/map/tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dlt                                                  # noqa: E402
import town                                                 # noqa: E402
from island import spec                                     # noqa: E402
from island.mesh import BACKED, CLOTH, LANTERN, WASHING, Mesh, below  # noqa: E402
from island.parts import quayside, stage, stalls                                   # noqa: E402


class HungTest(unittest.TestCase):
    def test_a_corner_on_the_line_is_held(self):
        m = Mesh()
        m.tri((0, 0, 3), (1, 0, 3), (0, 1, 3), (1, 1, 1))
        with m.hung(CLOTH, (0.0, 1.0), below((0, 0, 2), (2, 0, 2))):
            m.tri((0, 0, 2), (2, 0, 2), (1, 0, 1.5), (1, 1, 1))
        self.assertEqual(len(m.hangs), 1)
        i, kind, _way, free = m.hangs[0]
        self.assertEqual((i, kind), (1, CLOTH))
        np.testing.assert_allclose(free, (0.0, 0.0, 0.5), atol=1e-9)

    def test_one_thing_made_in_two_blocks_swings_as_one(self):
        m = Mesh()
        for z in (1.0, 0.8):
            with m.hung(LANTERN, None, below((0, 0, 2)), own=(0, 0, 2)):
                m.tri((0, 0, z), (0.1, 0, z), (0, 0.1, z), (1, 1, 1))
        self.assertEqual(m.hangs[0][2], m.hangs[1][2])

    def test_the_awning_of_a_stall_keeps_its_roof(self):
        """Its hems hang from the edge of the roof, which stands on posts and does not move."""
        m = Mesh()
        stalls.fair_stall(m, 0.0, 0.0, 0.0, 'fish', 'red', np.random.default_rng(1), *spec.QUAY_COUNTER)
        cloth = [(i, free) for i, kind, _way, free in m.hangs if kind == BACKED]
        self.assertGreater(len(cloth), 50)
        self.assertLess(max(max(free) for _i, free in cloth), 0.6)
        for i, _free in cloth:
            a, b, c = (np.asarray(p, float) for p in m.V[i])
            n = np.cross(b - a, c - a)
            self.assertLess(abs(n[2]), 0.5 * np.linalg.norm(n))       # upright: a hem, no part of the roof

    def test_the_awning_of_a_thrown_stall_is_held_at_both_ends(self):
        """The posts hold it above and its wet weight on the stones; the wind lifts what is between."""
        m = Mesh()
        stalls.thrown(m, 3.0, -20.0, 1.0, 'fish', 'red', np.random.default_rng(1), *spec.QUAY_COUNTER)
        ways = [way for _i, _kind, way, _free in m.hangs]
        canvas = max(set(ways), key=ways.count)                                    # (the scallops of the counter hang too, each piece in its own way)
        rows = [(p[2] - 1.0, free) for i, _kind, way, frees in m.hangs if way == canvas for p, free in zip(m.V[i], frees)]
        self.assertTrue(all(free < 0.1 for up, free in rows if up < 0.05 or up > 1.15))
        self.assertAlmostEqual(max(free for _up, free in rows), spec.FAIR_STALL['slack'], delta=0.02)

    def test_the_washing_of_the_art_hangs_once(self):
        """The cloths on the front of the row are taken out of its model and hung in its place, each from its own line."""
        m = Mesh()
        town.art_cloth(m)
        self.assertEqual(len(m.hangs), len(m.V))
        kinds = [kind for _i, kind, _way, _free in m.hangs]
        self.assertGreater(min(kinds.count(WASHING), kinds.count(CLOTH)), 20)      # the washing before the wall, the hem of the awning
        self.assertLess(max(max(free) for _i, _kind, _way, free in m.hangs), 1.0)
        for name, meshes, _ao in town.art_pieces():
            if name in spec.ART_CLOTH:
                self.assertFalse(any(town.loose_cloth(mesh).any() for mesh in meshes))

    def test_the_hook_of_the_crane_hangs_whole(self):
        m = Mesh()
        quayside.crane_hook(m)
        self.assertEqual(len(m.hangs), len(m.V))
        k = spec.QUAYSIDE['crane']
        self.assertAlmostEqual(max(max(free) for *_rest, free in m.hangs), k['tip'] - k['hook'] + 0.17, delta=0.03)

    def test_the_rags_of_the_sail_are_held_by_the_yard(self):
        """Each rag begins on the yard, whole, and none is longer than the spec says."""
        m = Mesh()
        stage.torn_sail(m)
        frees = [free for *_rest, free in m.hangs]
        self.assertGreater(len(frees), 100)
        self.assertLessEqual(max(map(max, frees)), max(long for _a, _b, long in spec.STAGE_STORM['yard']['rags']) + 1e-6)
        self.assertGreater(sum(min(free) == 0.0 for free in frees), 10)

    def test_what_hangs_keeps_its_triangle_in_the_town(self):
        """Triangles that the town leaves out shift those after them."""
        t = dlt.TownFile()
        t.hang([(1, CLOTH, 0.5, (0, 0, 1)), (3, LANTERN, 0.0, (0.2, 0.3, 0.4))], 100, np.array([True, False, True, True]), aboard=dlt.ABOARD_STAGE)
        rows = np.concatenate(t.hangs)
        self.assertEqual(rows["polygon"].tolist(), [102])
        self.assertEqual(rows["kind"].tolist(), [LANTERN + dlt.HANG_KINDS])


if __name__ == "__main__":
    unittest.main()
