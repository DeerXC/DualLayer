"""The courses of the walls beside a stair (island/parts/flights.py stair_wall; docs/DESIGN.md 7.13)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from island import land  # noqa: E402
from island.parts import flights  # noqa: E402


class Kept:
    """Takes the stones of a wall in the place of the mesh."""

    def __init__(self):
        self.stones = []

    def blocks(self, quads, *_):
        self.stones += list(np.asarray(quads, float).reshape(-1, 4, 3))

    def face(self, *_):
        pass


class Flat:
    def at(self, x, y):
        return -1.0


def wall(tops):
    """A straight wall whose top passes the points (metres along it, height)."""
    run = flights.Run.along_line([(s, 0.0) for s, _z in tops], [(0.0, 1.0)] * len(tops), [z for _s, z in tops])
    run.low = 0.0
    return run


class StairWallTest(unittest.TestCase):
    def test_the_courses_go_with_the_coping(self):
        """A wall 6 m long that climbs 3 m, of every kind: the bed and the top of each stone go with the slope."""
        for kind in ("all", "rock", "garden"):
            w = {**land.STAIR_WALL["all"], **land.STAIR_WALL[kind]}
            heap = Kept()
            flights.stair_wall(heap, wall([(0.0, 1.0), (6.0, 4.0)]), Flat(), w, np.random.default_rng(5))
            self.assertGreater(len(heap.stones), 60)
            for a, b, c, d in heap.stones:
                wide = b[0] - a[0] + w["joint"]                                     # the heights are those at the middle of the joints
                self.assertAlmostEqual((b[2] - a[2]) / wide, 0.5, 6)
                self.assertAlmostEqual((c[2] - d[2]) / wide, 0.5, 6)

    def test_a_post_stands_where_a_wall_comes_to_a_landing(self):
        """At both ends of a level stretch of 3 m, and none at one of 1 m; the walls between go a little into the posts."""
        w = land.STAIR_WALL["all"]
        long, short = wall([(0, 1), (3, 2.5), (6, 2.5), (9, 4)]), wall([(0, 1), (3, 2.5), (4, 2.5), (7, 4)])
        walls, posts = flights.at_landings([(1, long, (False, True))], w)
        np.testing.assert_allclose([c[0] for c, *_ in posts], [3.0, 6.0])
        self.assertEqual([joined for _side, _run, joined in walls], [(False, True), (True, True), (True, True)])
        for _side, run, _joined in walls:
            self.assertEqual(run.kinks, [])
        walls, posts = flights.at_landings([(1, short, (False, True))], w)
        self.assertEqual((len(walls), len(posts)), (1, 0))

    def test_the_rail_of_a_timber_stair_goes_on_to_its_foot(self):
        """The walls of a flight begin past the way at its foot; the rail that stands for one goes on down beside the steps, as high over them, and no wall further up gets a second foot."""
        treads = [flights.Tread((0.0, 0.3 * i), (1.8, 0.3 * i), (0.0, 0.3 * i + 0.3), (1.8, 0.3 * i + 0.3), 0.17 * i, 0.17 * i - 0.17) for i in range(30)]
        side = lambda x, i: flights.Run.along_line([(x, 0.3 * i + 0.15), (x, 9.0)], [(1.0, 0.0)] * 2, [0.17 * i + 0.9, 6.0])
        for x in (-0.1, 1.9):
            at, top = flights.foot_post(side(x, 8), treads, 2)
            np.testing.assert_allclose(at, (x, 0.75), atol=1e-9)
            self.assertAlmostEqual(top - treads[2].top, 0.9)
            self.assertIsNone(flights.foot_post(side(x, 25), treads, 2))
            self.assertIsNone(flights.foot_post(side(x, 1), treads, 2))


if __name__ == "__main__":
    unittest.main()
