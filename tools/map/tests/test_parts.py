"""Tests of the parts library's solids (tools/map/island/solids/parts.py), from the project root:  python -m unittest discover -s tools/map/tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from island import spec  # noqa: E402
from island.solids import office, parts  # noqa: E402
from island.solids.parts import Face  # noqa: E402


class FaceTest(unittest.TestCase):
    def test_out_of_the_wall_is_out_on_every_side(self):
        """A block 1 m out from a face (v from -1 to 0) lies on the outer side of the face, whichever way the face looks."""
        for side, outer in (("south", lambda b: b.y1 <= 10.0), ("north", lambda b: b.y0 >= 10.0),
                            ("east", lambda b: b.x0 >= 10.0), ("west", lambda b: b.x1 <= 10.0)):
            b = parts.block(Face(side, 10.0), "stone", "test", 1.0, 3.0, -1.0, 0.0, 0.0, 1.0)
            self.assertTrue(outer(b), side)
            self.assertAlmostEqual(abs((b.x1 - b.x0) * (b.y1 - b.y0)), 2.0)

    def test_a_face_looks_to_the_compass(self):
        with self.assertRaises(ValueError):
            parts.block(Face("up", 0.0), "stone", "test", 0, 1, -1, 0, 0, 1)


class AgeTest(unittest.TestCase):
    def test_a_fallen_part_has_no_solids_in_b(self):
        O = spec.OFFICE
        self.assertTrue(office.stair_solids("A"))
        self.assertEqual(office.stair_solids("B"), [])
        self.assertTrue(office.rail("A"))
        self.assertEqual(office.rail("B"), [])
        self.assertTrue(parts.standing(O["landing"], "B"))                 # stone lasts: the landing has no age

    def test_the_stair_climbs_to_the_landing(self):
        O = spec.OFFICE
        T = office.stair_treads()
        self.assertEqual(len(T), O["stair"]["n"])
        self.assertAlmostEqual(T[-1][1], O["landing"]["x"][0])
        self.assertAlmostEqual(T[-1][2], office.SILL_Z)
        for (_, _, low), (_, _, high) in zip(T, T[1:]):
            self.assertLessEqual(high - low, 0.45)                        # a step the body walks (DESIGN 3.7)

    def test_the_corbels_hold_the_landing(self):
        slab, *corbels = office.landing()
        self.assertEqual(len(corbels), 2)
        for c in corbels:
            self.assertAlmostEqual(c.z1, slab.z0)
            self.assertTrue(slab.x0 <= c.x0 and c.x1 <= slab.x1)
            self.assertEqual(c.y1, slab.y1)                                # on the wall


if __name__ == "__main__":
    unittest.main()
