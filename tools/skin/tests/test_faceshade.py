"""test_faceshade.py - the drawn shade of the face (tools/skin/faceshade.py).

    python -m unittest discover -s tools/skin/tests
"""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import faceshade  # noqa: E402


class Turns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = faceshade.turns()

    def at(self, turn, up):
        return self.table[int((faceshade.HIGH - up) * faceshade.METRE), int((turn + faceshade.WIDE) * faceshade.DEGREE)]

    def test_the_drawn_masks_are_in_it(self):
        """At a drawn turn of the light what the table says is in the shade is that mask and those before it."""
        shade = np.zeros(self.table.shape, bool)
        for turn, line, shaded, lit in faceshade.KEYS[:-1]:
            shade |= faceshade.mask(line, shaded, lit)
            self.assertLess(((self.table <= turn) != shade).mean(), 0.01, turn)

    def test_the_far_side_falls_first(self):
        self.assertLess(self.at(-60, 1.47), self.at(-5, 1.47))
        self.assertLess(self.at(-5, 1.47), self.at(40, 1.47))

    def test_the_cheek_keeps_its_light_under_the_far_eye(self):
        self.assertGreater(self.at(-33, 1.480), 90)             # inside the drawn triangle
        self.assertLess(self.at(-60, 1.480), 86)                # and round it the shade is there


if __name__ == "__main__":
    unittest.main()
