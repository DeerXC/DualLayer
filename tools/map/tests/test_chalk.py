"""Tests of Sora's chalk drawings (docs/DESIGN.md 7.7; parts/chalk.py): python -m unittest discover -s tools/map/tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from island import spec                                     # noqa: E402
from island.parts import chalk                              # noqa: E402

REACH = 1.65             # metres over the ground: as high as a child of seven draws with the arm up


class ChalkTest(unittest.TestCase):
    def test_five_places_have_five_pictures(self):
        names = [row[0] for row in spec.CHALK["at"]]
        self.assertEqual(len(names), 5)
        self.assertEqual(sorted(names), sorted(chalk.PICTURES))

    def test_a_drawing_is_as_high_and_as_wide_as_a_child_reaches(self):
        for name, _house, _x, _y, foot, _pale in spec.CHALK["at"]:
            points = [p for _colour, _wide, line in chalk.PICTURES[name] for p in line]
            self.assertLess(max(p[1] for p in points) + foot, REACH, name)
            self.assertGreaterEqual(min(p[1] for p in points), 0.0, name)
            self.assertLess(max(abs(p[0]) for p in points), 0.45, name)


if __name__ == "__main__":
    unittest.main()
