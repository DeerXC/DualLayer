"""test_collar.py - the round collar (tools/skin/collar.py), laid on a cone in the place of the shoulders.

    python -m unittest discover -s tools/skin/tests
"""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import collar  # noqa: E402
import cook  # noqa: E402

CUT = collar.Collar(**cook.look_tables(pathlib.Path(__file__).resolve().parents[3] / "data/character/sora.toml")["collar"])


def cone():
    """Triangles of a cone round the neck: open inside 4 cm, falling as fast as it goes out."""
    turn = np.radians(np.arange(0, 361, 6.0))
    ring = lambda r: np.column_stack((r * np.sin(turn), np.full(len(turn), 1.08 - r), CUT.middle + r * np.cos(turn)))
    a, b = ring(0.04), ring(0.20)
    return np.concatenate((np.stack((a[:-1], b[:-1], b[1:]), 1), np.stack((a[:-1], b[1:], a[1:]), 1)))


class Collar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.left, cls.out_left), (cls.right, cls.out_right) = (collar.half(CUT, cone(), side) for side in (-1, 1))

    def test_the_halves_mirror_each_other(self):
        np.testing.assert_allclose(self.left * (-1, 1, 1), self.right, atol=1e-9)

    def test_it_lies_on_the_cloth(self):
        """Over the surface everywhere, high at the neck and close at the edge."""
        over = (self.right[..., 1] - 1.08 + np.hypot(self.right[..., 0], self.right[..., 2] - CUT.middle)) / 2 ** 0.5
        self.assertGreater(over.min(), 0.5 * CUT.edge)
        self.assertAlmostEqual(over[0].mean(), CUT.fold, delta=0.002)
        self.assertAlmostEqual(over[-1].mean(), CUT.edge, delta=0.002)

    def test_it_is_as_wide_as_said(self):
        """Measured along the cloth, in the middle of a half, where no corner is round."""
        wide = np.linalg.norm(np.diff(self.right, axis=0), axis=2).sum(0)
        self.assertAlmostEqual(wide[collar.AROUND // 2], CUT.width[1], delta=0.006)
        self.assertLess(wide[0], 0.5 * wide[6])

    def test_the_front_looks_up(self):
        for side, grid, out in ((-1, self.left, self.out_left), (1, self.right, self.out_right)):
            p, uv, tri = collar.shell(grid, out, side)
            _, n = collar.facing(p, tri, (0, 1, 0))
            self.assertGreater(n[:, 1].mean(), 0.3)
            self.assertTrue(((uv >= 0) & (uv <= 1)).all())

    def test_the_dress_is_asked_for_its_top(self):
        flat = np.array([[[0, y, 0], [1, y, 0], [0, y, 1]] for y in (1.0, 2.0)], float)
        y = collar.top_of(flat, np.array([0.2, 0.9]), np.array([0.2, 0.9]))
        self.assertEqual(y[0], 2.0)
        self.assertTrue(np.isnan(y[1]))


if __name__ == "__main__":
    unittest.main()
