"""Tests of what hangs in the wind (docs/DESIGN.md 6.13; Mesh.hung, dlt.py hang), from the project root: python -m unittest discover -s tools/map/tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dlt                                                  # noqa: E402
from island import spec                                     # noqa: E402
from island.mesh import BACKED, CLOTH, LANTERN, Mesh, below  # noqa: E402
from island.parts import fair, stalls                             # noqa: E402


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

    def test_a_shade_stays_on_its_walls(self):
        """The sheet from wall to wall moves between its battens and not at them."""
        m = Mesh()
        fair.shade_cloth(m, ((0, 0, 5), (2, 0, 5), (2.5, -6, 3), (0.5, -6, 3)), 0.4, ((1, 1, 1), (0, 0, 0)))
        rows = [(p, free) for i, _kind, _way, frees in m.hangs for p, free in zip(m.V[i], frees)]
        self.assertTrue(all(free < 1e-6 for p, free in rows if p[1] > -1e-6 or p[1] < -6 + 1e-6))
        self.assertAlmostEqual(max(free for _p, free in rows), 0.4, delta=0.01)

    def test_what_hangs_keeps_its_triangle_in_the_town(self):
        """Triangles that the town leaves out shift those after them."""
        t = dlt.TownFile()
        t.hang([(1, CLOTH, 0.5, (0, 0, 1)), (3, LANTERN, 0.0, (0.2, 0.3, 0.4))], 100, np.array([True, False, True, True]), on_stage=True)
        rows = np.concatenate(t.hangs)
        self.assertEqual(rows["polygon"].tolist(), [102])
        self.assertEqual(rows["kind"].tolist(), [LANTERN + dlt.HANG_ON_STAGE])


if __name__ == "__main__":
    unittest.main()
