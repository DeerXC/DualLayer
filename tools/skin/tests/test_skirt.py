"""test_skirt.py - the pleated skirt and its cage (tools/skin/skirt.py), round a body made of two ovals.

    python -m unittest discover -s tools/skin/tests
"""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import skirt  # noqa: E402


def tube(grow):
    turn = np.radians(np.arange(0, 360, 4.0))
    return np.concatenate([np.column_stack((0.12 * grow * np.sin(turn), np.full(len(turn), y), 0.09 * grow * np.cos(turn)))
                           for y in np.arange(0.68, 1.13, 0.01)])


class Skirt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = tube(1.0)
        cls.grid = skirt.sheet(tube(1.05), cls.body)
        cls.cage = skirt.cage(tube(1.05), cls.body)

    def test_the_cage_is_a_grid_outside_the_body(self):
        self.assertEqual(self.cage.shape, (len(skirt.ROWS), skirt.CAGE, 3))
        inside = (self.cage[..., 0] / 0.12) ** 2 + (self.cage[..., 2] / 0.09) ** 2
        self.assertGreater(inside.min(), 1.0)

    def test_the_folds_lie_under_the_next_pleat(self):
        """At the hem the fold is further round than the next crease, and nearer to the axis."""
        hem = self.grid[-1].reshape(skirt.PLEATS, len(skirt.FACE) + 1, 3)
        way = np.arctan2(hem[..., 0], hem[..., 2] - skirt.HEM[3])
        out = np.hypot(hem[..., 0], hem[..., 2] - skirt.HEM[3])
        ahead = (way[:, -1] - np.roll(way[:, 0], -1) + np.pi) % (2 * np.pi) - np.pi
        self.assertTrue((ahead > 0).all())
        self.assertTrue((out[:, -1] < np.roll(out[:, 0], -1) - 0.5 * skirt.DEPTH[1]).all())

    def test_the_drawn_front_is_outward(self):
        p, n, uv, tri = skirt.faces(self.grid)
        cross = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        self.assertGreater((np.sum(cross * n[tri[:, 0]], 1) > 0).mean(), 0.95)
        faces = uv[:, 0] * skirt.PLEATS % 1 < 0.7                # the faces, without the ways back
        self.assertGreater(np.sum(n * p * (1, 0, 1), 1)[faces].mean(), 0.05)
        self.assertTrue(((uv >= 0) & (uv <= 1)).all())

    def test_the_body_under_it_is_taken_out(self):
        square = [[0, 0.95, 0], [0.1, 0.95, 0], [0, 1.0, 0], [0, 0.85, 0]]      # a triangle under it, one that reaches out
        cooked = {"positions": np.array(square), "indices": np.array([0, 1, 2, 0, 1, 3, 0, 1, 2]),
                  "materials": [{"body": True}, {"body": False}],
                  "parts": [{"material": 0, "first": 0, "count": 6}, {"material": 1, "first": 6, "count": 3}]}
        skirt.hide(cooked)
        self.assertEqual(cooked["indices"].tolist(), [0, 1, 3, 0, 1, 2])
        self.assertEqual([(q["first"], q["count"]) for q in cooked["parts"]], [(0, 3), (3, 3)])


if __name__ == "__main__":
    unittest.main()
