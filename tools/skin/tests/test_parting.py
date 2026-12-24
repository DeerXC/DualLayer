"""test_parting.py - a part cut in two at a height (tools/skin/parting.py): a strip of cloth and a triangle beside it.

    python -m unittest discover -s tools/skin/tests
"""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import parting  # noqa: E402


def strip():
    """Two triangles from y 0 to y 1, hung from joint 1 above and joint 2 below, and a triangle of another part."""
    places = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [5, 0, 0], [6, 0, 0], [5, 1, 0]], float)
    count = len(places)
    return {"positions": places, "normals": np.tile([0.0, 0, 1], (count, 1)), "uvs": places[:, :2].copy(),
            "tangents": np.tile([1.0, 0, 0, 1], (count, 1)), "joints": [{}, {}, {}, {}],
            "joint_ids": np.array([[2 if p[1] == 0 else 1, 0, 0, 0] for p in places], np.uint8),
            "weights": np.tile(np.array([255, 0, 0, 0], np.uint8), (count, 1)),
            "indices": np.array([0, 1, 2, 1, 3, 2, 4, 5, 6], np.uint32), "expressions": [{"moves": [(6, [0, 0, 1])]}],
            "materials": [{"name": "Dress", "body": False}, {"name": "Other", "body": False}],
            "parts": [{"material": 0, "first": 0, "count": 6}, {"material": 1, "first": 6, "count": 3}]}


def area(cooked, part):
    p = cooked["positions"][cooked["indices"][part["first"]:part["first"] + part["count"]]].reshape(-1, 3, 3)
    return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] / 2


class Parting(unittest.TestCase):
    def setUp(self):
        self.cooked = strip()
        self.lower = parting.part_at(self.cooked, parting.part_of(self.cooked, "Dress"), 0.25, "Skirt")

    def test_nothing_is_lost_and_nothing_turned(self):
        upper = parting.part_of(self.cooked, "Dress")
        self.assertAlmostEqual(area(self.cooked, upper).sum(), 0.75)
        self.assertAlmostEqual(area(self.cooked, self.lower).sum(), 0.25)
        for part in (upper, self.lower):
            self.assertGreater(area(self.cooked, part).min(), 0)

    def test_the_new_corners_share_their_edge(self):
        at = np.isclose(self.cooked["positions"][:, 1], 0.25)
        self.assertEqual(at.sum(), 6)                       # three on the cut, once for each side
        np.testing.assert_allclose(self.cooked["uvs"][at], self.cooked["positions"][at][:, :2])
        for ids, weights in zip(self.cooked["joint_ids"][at], self.cooked["weights"][at]):
            self.assertAlmostEqual(dict(zip(ids[:2].tolist(), weights[:2].tolist()))[2] / 255, 0.75, delta=0.01)

    def test_the_parts_share_no_vertex_and_the_rest_is_as_it_was(self):
        runs = [set(self.cooked["indices"][p["first"]:p["first"] + p["count"]].tolist()) for p in self.cooked["parts"]]
        self.assertFalse(runs[0] & runs[1] or runs[0] & runs[2] or runs[1] & runs[2])
        other = parting.part_of(self.cooked, "Other")
        self.assertAlmostEqual(area(self.cooked, other).sum(), 0.5)
        [(moved, _)] = self.cooked["expressions"][0]["moves"]
        self.assertEqual(self.cooked["positions"][moved].tolist(), [5, 1, 0])
        self.assertEqual(sum(p["count"] for p in self.cooked["parts"]), len(self.cooked["indices"]))

    def test_a_height_beside_the_part_is_an_error(self):
        with self.assertRaises(ValueError):
            parting.part_at(self.cooked, parting.part_of(self.cooked, "Other"), 2.0, "None")


if __name__ == "__main__":
    unittest.main()
