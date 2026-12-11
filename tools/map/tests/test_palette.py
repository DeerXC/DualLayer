"""Tests of the palette of each moment (tools/map/island/palette.py, tools/map/town/materials.py, docs/DESIGN.md 6.10), from the project root:
python -m unittest discover -s tools/map/tests

The town file the game loads (data/town.dlt, python tools/dlmap.py build) holds the palette: every material keeps within the chroma of its moment, a dark leans to the
moment's blue-violet and is not black, what shines is the one warm accent, and the light turns the reference wall into the key frame's colour.
"""
import math
import os
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
import dlt  # noqa: E402
from island import palette as P  # noqa: E402
from town import materials as mats  # noqa: E402

TOWN = os.path.join(ROOT, '..', '..', 'data', 'town.dlt')
ROUNDING = 0.012          # the chroma that the rounding of a colour to eight bits and the clip into the screen's colours can add


def hue_gap(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


class TestFit(unittest.TestCase):
    def test_lightness_kept_in_a(self):
        for c in [(0.93, 0.79, 0.54), (0.70, 0.25, 0.18), (0.30, 0.48, 0.30)]:
            self.assertAlmostEqual(mats.to_lch(mats.fit(c, "A"))[0], mats.to_lch(c)[0], delta=0.01)

    def test_b_is_darker_and_greyer(self):
        c = (0.70, 0.25, 0.18)
        La, Ca, _ = mats.to_lch(mats.fit(c, "A"))
        Lb, Cb, _ = mats.to_lch(mats.fit(c, "B"))
        self.assertLess(Lb, La)
        self.assertLess(Cb, Ca)

    def test_a_dark_turns_blue_violet(self):
        tar = mats.fit((0.14, 0.12, 0.11), "A")       # a warm near black
        self.assertGreater(tar[2], tar[0])          # bluer than red: no warm black
        self.assertGreater(min(tar), 0.05)


class TestLight(unittest.TestCase):
    def test_light_turns_the_wall_into_the_key_frame(self):
        wall = mats.to_linear(mats.hex_colour(P.REFERENCE_WALL))
        lum = np.array([0.2126, 0.7152, 0.0722])
        for w in "AB":
            light = mats.light_of(w)
            for key in ("sun", "bounce"):
                lit = wall * mats.to_linear(light[key])
                hexc, level = P.LIGHT[w][key]
                self.assertLess(hue_gap(mats.to_lch(mats.to_srgb(lit))[2], mats.to_lch(mats.hex_colour(hexc))[2]), 3.0, (w, key))
                self.assertAlmostEqual(float(mats.to_linear(light[key]) @ lum), level, delta=0.01 * level + 0.002)


@unittest.skipUnless(os.path.exists(TOWN), "no data/town.dlt: python tools/dlmap.py build")
class TestTownFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.town = dlt.read(TOWN)

    def materials(self):
        for name, (a, b, sa, sb) in zip(self.town["materials"], self.town["colours"]):
            yield name, {"A": (a, sa), "B": (b, sb)}

    def test_few_hues_low_chroma(self):
        for name, both in self.materials():
            if name == "water":                     # the water's colour is drawn by its own shader (6.6)
                continue
            for w, (c, shines) in both.items():
                if not shines:
                    self.assertLessEqual(mats.to_lch(c)[1], mats.chroma_cap(w, name.split(" ")[0]) + ROUNDING, (name, w, c))

    def test_darks_are_not_black(self):
        for name, both in self.materials():
            for w, (c, shines) in both.items():
                L, C, h = mats.to_lch(c)
                dark_l, dark_h, _ = P.ALBEDO[w]["dark"]
                if not shines and L < 0.5 * dark_l:     # deep in the darks: mostly the moment's blue-violet
                    self.assertLess(hue_gap(h, dark_h), 60.0, (name, w, c))

    def test_one_warm_accent(self):
        for name, both in self.materials():
            for w, (c, shines) in both.items():
                if shines:
                    self.assertLess(hue_gap(mats.to_lch(c)[2], mats.to_lch(mats.accent(w))[2]), 12.0, (name, w, c))   # a pale glass is clipped into the screen's colours


if __name__ == "__main__":
    unittest.main()
