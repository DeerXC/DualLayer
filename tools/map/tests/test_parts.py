"""Tests of the parts library's solids (tools/map/island/solids/parts.py), from the project root:  python -m unittest discover -s tools/map/tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from island import spec  # noqa: E402
from island.parts import aerial  # noqa: E402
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


class AerialTest(unittest.TestCase):
    def test_a_hand_reaches_the_knot_and_a_body_passes(self):
        """The knot at a hand's height in both shapes; 0.8 m free (bent, 0.7) between the mast and the rail of the office's stair, as high as a body and a jump (4 m)."""
        rail = spec.OFFICE["y0"] - spec.OFFICE["stair"]["out"]
        for bent in (False, True):
            self.assertAlmostEqual(aerial.point(spec.AERIAL["knot"], bent)[2] - spec.QUAY_Z, 1.6, delta=0.05)
            for k in range(41):
                self.assertGreaterEqual(rail - aerial.point(0.1 * k, bent)[1] - spec.AERIAL["radius"], 0.7 if bent else 0.8)

    def test_the_bend_goes_toward_the_hook(self):
        """Bent, its head hangs more than 2.5 m toward the ring that the line pulls from; straight, it stands over its foot, over every lamp of the quay."""
        head, (x, y) = aerial.point(spec.AERIAL["length"], True), spec.AERIAL["foot"]
        ux, uy = aerial.toward()
        self.assertGreater((head[0] - x) * ux + (head[1] - y) * uy, 2.5)
        self.assertAlmostEqual((head[0] - x) * uy - (head[1] - y) * ux, 0.0)
        self.assertGreater(head[2] - spec.QUAY_Z, 2 * spec.QUAY_LAMPS["height"])
        self.assertEqual(tuple(aerial.point(spec.AERIAL["length"], False)[:2]), (x, y))

    def test_the_rope_lies_on_the_mast(self):
        """Each point of the rope is its own thickness off the mast, and the loose end begins where the last turn stops."""
        turns = aerial.wound(1.9, 1.1, aerial.TURNS, 0.0)
        for p in turns:
            gap = min(float(((p - aerial.point(0.01 * k, True)) ** 2).sum()) ** 0.5 for k in range(90, 220))
            self.assertAlmostEqual(gap, spec.AERIAL["radius"] + 0.012, delta=0.005)

    def test_each_look_fits_the_file(self):
        for thing in aerial.aerial_things():
            for box in thing["boxes"]:
                self.assertLessEqual(len(box[6]), 32)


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
