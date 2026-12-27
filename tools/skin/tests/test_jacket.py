"""Tests of jacket_shape.py: python -m unittest discover tools/skin/tests"""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jacket_shape as shape  # noqa: E402

HOLE = {"y": 0.01, "z": 1.30, "ry": 0.05, "rz": 0.06, "share_under": 0.1, "share_over": 0.5}


class Curves(unittest.TestCase):
    def test_smooth_goes_from_none_to_all(self):
        np.testing.assert_allclose(shape.smooth([-1, 2, 3, 4, 9], 2, 4), [0, 0, 0.5, 1, 1])

    def test_a_spline_meets_its_ends_in_even_steps(self):
        line = shape.spline([(0, 0), (1, 1), (3, 1)], 50)
        np.testing.assert_allclose(line[[0, -1]], [(0, 0), (3, 1)], atol=1e-12)
        steps = np.linalg.norm(np.diff(line, axis=0), axis=1)
        self.assertLess(np.ptp(steps), 0.01 * steps.mean())


class Grids(unittest.TestCase):
    def test_fill_keeps_what_is_known_and_bridges_the_rest(self):
        grid = np.tile(np.arange(5.0)[:, None], (1, 6))
        known = np.ones((5, 6), bool)
        known[2] = False
        filled = shape.fill(np.where(known, grid, 99.0), known, 200)
        np.testing.assert_allclose(filled, grid, atol=1e-9)

    def test_blur_with_the_slope_leaves_a_slope_alone(self):
        grid = np.tile(np.arange(5.0)[:, None], (1, 6))
        np.testing.assert_allclose(shape.blur(grid, 10, slope=True), grid, atol=1e-12)
        self.assertGreater(shape.blur(grid, 10, slope=False)[0, 0], 0.1)

    def test_ease_holds_the_first_and_the_last_row(self):
        grid = np.random.default_rng(1).random((6, 8, 3))
        eased = shape.ease(grid, 5)
        np.testing.assert_array_equal(eased[[0, -1]], grid[[0, -1]])
        self.assertLess(np.ptp(eased[2:4]), np.ptp(grid[2:4]))

    def test_sample_goes_round_in_the_columns(self):
        grid = np.array([[0.0, 1.0, 2.0], [10.0, 11.0, 12.0]])
        self.assertAlmostEqual(shape.sample(grid, 0.5, 2.5), 6.0)


class Armhole(unittest.TestCase):
    def test_the_oval_is_below_none_inside(self):
        self.assertAlmostEqual(shape.oval(0.06, 1.30, HOLE), 0)
        self.assertLess(shape.oval(0.01, 1.30, HOLE), 0)
        self.assertGreater(shape.oval(0.01, 1.40, HOLE), 0)
        self.assertLess(shape.oval(0.06, 1.30, HOLE, 0.01), 0)

    def test_the_seam_takes_more_of_the_arm_on_the_shoulder(self):
        np.testing.assert_allclose(shape.seam_share(np.array([1.24, 1.36]), HOLE), [0.1, 0.5])

    def test_trunk_and_sleeve_share_alike_at_the_seam(self):
        on_seam = np.array([[0.13, 0.01, 1.36], [-0.13, 0.01, 1.36], [0.13, 0.06, 1.30]])
        np.testing.assert_allclose(shape.trunk_share(on_seam, HOLE), shape.seam_share(on_seam[:, 2], HOLE), rtol=0.01)

    def test_the_trunk_away_from_the_armhole_stays(self):
        away = np.array([[0.13, 0.01, 1.19], [0.05, 0.01, 1.36]])
        np.testing.assert_allclose(shape.trunk_share(away, HOLE), 0, atol=1e-12)


class Opening(unittest.TestCase):
    def test_the_distance_from_an_outline_is_signed(self):
        square = np.array([(0, 0), (2, 0), (2, 2), (0, 2)], float)
        self.assertAlmostEqual(shape.outside(1.0, 0.5, square), -0.5)
        self.assertAlmostEqual(shape.outside(3.0, 1.0, square), 1.0)
        self.assertAlmostEqual(shape.outside(3.0, 3.0, square), 2 ** 0.5)

    def test_the_pattern_opens_at_the_neck_and_not_below_the_zip(self):
        outline = shape.opening(shape.pattern()["opening"])
        self.assertLess(shape.outside(0.0, 1.38, outline), 0)
        self.assertGreater(shape.outside(0.0, 1.15, outline), 0)


if __name__ == "__main__":
    unittest.main()
