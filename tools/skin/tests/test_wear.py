"""Tests of wear.py: python -m unittest discover tools/skin/tests"""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import wear  # noqa: E402


def figure():
    """A body triangle at the height of the shorts, one below them, and one triangle of the shorts."""
    places = np.array([[0.05, 0.90, 0.06], [0.08, 0.92, 0.06], [0.06, 0.94, 0.06],
                       [0.05, 0.50, 0.06], [0.08, 0.52, 0.06], [0.06, 0.54, 0.06],
                       [0.15, 0.80, 0.10], [0.05, 0.80, 0.10], [-0.15, 1.10, -0.10]], np.float32)
    return {"positions": places, "normals": np.tile(np.array([0, 0, 1], np.float32), (9, 1)), "indices": np.arange(9, dtype=np.uint32),
            "materials": [{"name": "Body", "body": True}, {"name": "Bottoms", "body": False}],
            "parts": [{"material": 0, "first": 0, "count": 6}, {"material": 1, "first": 6, "count": 3}]}


TABLE = {"cloth": "Bottoms", "axis": 0.05, "hides": [0.80, 1.0], "at": [[0.8, 0.5, 0.8], [1.0, 1.0, 1.0]]}


class TakeIn(unittest.TestCase):
    def test_scales_the_cloth_by_height_and_leaves_the_waist(self):
        f = figure()
        wear.take_in(f, [TABLE])
        np.testing.assert_allclose(f["positions"][6], [0.10, 0.80, 0.08], atol=1e-6)
        np.testing.assert_allclose(f["positions"][7], [0.05, 0.80, 0.08], atol=1e-6)
        np.testing.assert_allclose(f["positions"][8], [-0.15, 1.10, -0.10], atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(f["normals"], axis=1), 1, atol=1e-6)

    def test_takes_away_only_the_skin_under_it(self):
        f = figure()
        wear.take_in(f, [TABLE])
        self.assertEqual(f["indices"].tolist(), [3, 4, 5, 6, 7, 8])

    def test_an_unknown_cloth_is_an_error(self):
        with self.assertRaises(ValueError):
            wear.take_in(figure(), [{**TABLE, "cloth": "Skirt"}])


if __name__ == "__main__":
    unittest.main()
