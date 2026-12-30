"""Tests of the palette of each moment (tools/map/island/palette.py, tools/map/town/materials.py, docs/DESIGN.md 6.2), from the project root:
python -m unittest discover -s tools/map/tests

The town file the game loads (data/town.dlt, python tools/dlmap.py build) holds the palette: a material keeps its own hue within the chroma of its moment, what
shines is the one warm accent, but for the red signal of the closed harbour.
"""
import os
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
import dlt  # noqa: E402
from island import mesh as M  # noqa: E402
from island import palette as P  # noqa: E402
from town import materials as mats  # noqa: E402

TOWN = os.path.join(ROOT, '..', '..', 'data', 'town.dlt')
ROUNDING = 0.012          # the chroma that the rounding of a colour to eight bits and the clip into the screen's colours can add


def hue_gap(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


class TestTable(unittest.TestCase):
    def test_one_colour_of_a_role_is_one_material(self):
        """The file holds dlt.MAX_MATERIALS materials: a mesh added later shares those that are there."""
        table = mats.Materials(dlt.TownFile())
        wood, trim, colour = M.ROLES.index("wood"), M.ROLES.index("trim"), (0.60, 0.44, 0.28)
        first = table.many([wood, trim], [colour, colour])
        self.assertNotEqual(first[0], first[1])
        self.assertEqual(table.many([wood], [colour])[0], first[0])

    def test_the_game_reads_as_many_materials_as_the_tool_writes(self):
        with open(os.path.join(ROOT, '..', '..', 'src', 'scene', 'TownFile.h'), encoding='utf-8') as source:
            reader = source.read()
        self.assertIn("kMaxMaterials = %d;" % dlt.MAX_MATERIALS, reader)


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

    def test_plants_are_the_strongest_colours(self):
        """6.2: a leaf up to 0.09, a petal up to 0.15; every other material but the roofs stays under both, at both moments.
        The wood of the storm night is above a leaf: its cap allows for the blue light, which takes about half of it."""
        self.assertEqual((mats.chroma_cap("A", "foliage"), mats.chroma_cap("A", "flower")), (0.090, 0.150))
        for w in "AB":
            others = [mats.chroma_cap(w, r) for r in M.ROLES if r not in ("foliage", "flower", "roof") and (w, r) not in (("B", "wood"), ("B", "wood_in"))]
            self.assertLess(max(others), mats.chroma_cap(w, "foliage"))
            self.assertLess(mats.chroma_cap(w, "foliage"), mats.chroma_cap(w, "flower"))

    def test_wood_is_brown(self):
        """6.2: the raw timber and the planks a step of colour lighter and darker (parts/harbour.py) are one brown in A, each clearly more saturated than any
        stone: shaders/lighting.hlsli OwnColour tells the two apart by the saturation (0.59 to 0.63)."""
        def saturation(c, role):
            c = mats.to_linear(mats.fit(c, "A", role=role))
            return float((max(c) - min(c)) / max(c))
        for step in (-1, 0, 1):
            plank = tuple(c + step * M.COLOUR_STEP for c in M.P["wood"])
            self.assertLess(hue_gap(mats.to_lch(plank)[2], 55.0), 5.0, plank)
            self.assertGreater(saturation(plank, "wood"), 0.63, plank)
        for stone in ("stone", "rock", "quay", "pave"):
            self.assertLess(saturation(M.P[stone], "stone"), 0.60, stone)

    def test_tones_of_one_stone_have_one_hue(self):
        """Rounded to a material, the stone of the walls keeps its hue in every tone a slab can have."""
        table = mats.Materials(dlt.TownFile())
        tones = [tuple(np.array(M.P["stone"]) * k) for k in np.linspace(0.5, 1.1, 40)]
        table.many([M.ROLE_ID["stone"]] * len(tones), tones)
        hues = [mats.to_lch(tuple(np.array(key[2:5]) * mats.PART))[2] for key in table.made]
        self.assertLess(max(hue_gap(a, b) for a in hues for b in hues), 1.0)

    def test_hue_kept(self):
        for c in [(0.93, 0.79, 0.54), (0.70, 0.25, 0.18), (0.30, 0.48, 0.30), (0.14, 0.12, 0.11)]:     # a wash, a red over the cap, a sage, a warm near black
            for w in "AB":
                self.assertLess(hue_gap(mats.to_lch(mats.fit(c, w))[2], mats.to_lch(c)[2]), 2.0, (c, w))   # each its own hue (6.2): no pull toward the moment


@unittest.skipUnless(os.path.exists(TOWN), "no data/town.dlt: python tools/dlmap.py build")
class TestTownFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.town = dlt.read(TOWN)

    def materials(self):
        for name, (a, b, sa, sb) in zip(self.town["materials"], self.town["colours"]):
            yield name, {"A": (a, sa), "B": (b, sb)}

    def test_chroma_capped(self):
        for name, both in self.materials():
            if name == "water":                     # the water is never drawn: the sea has its own shader (6.6)
                continue
            for w, (c, shines) in both.items():
                if not shines:
                    self.assertLessEqual(mats.to_lch(c)[1], mats.chroma_cap(w, name.split(" ")[0]) + ROUNDING, (name, w, c))

    def test_the_flowers_keep_their_colour(self):
        """The geraniums and the bougainvillea are flowers in the file, and are stronger in A than a leaf may be."""
        chroma = [mats.to_lch(both["A"][0])[1] for name, both in self.materials() if name.startswith("flower")]
        self.assertGreater(len(chroma), 1)
        self.assertGreater(max(chroma), mats.chroma_cap("A", "foliage"))

    def test_the_signal_is_red(self):
        """The one light that is no lantern says a word of its own (7.13), so its hue stands well apart from the accent of what shines."""
        lit = [both["B"] for name, both in self.materials() if name.startswith("lit signal")]
        self.assertEqual(len(lit), 2)
        for c, shines in lit:
            self.assertTrue(shines)
            self.assertLess(hue_gap(mats.to_lch(c)[2], 29.0), 8.0, c)               # the red of the screen
            self.assertGreater(hue_gap(mats.to_lch(c)[2], mats.to_lch(mats.accent("B"))[2]), 30.0, c)

    def test_one_warm_accent(self):
        for name, both in self.materials():
            if name.startswith("lit signal"):
                continue
            for w, (c, shines) in both.items():
                if shines:
                    self.assertLess(hue_gap(mats.to_lch(c)[2], mats.to_lch(mats.accent(w))[2]), 24.0 if name.startswith("lit sail") else 12.0, (name, w, c))   # a pale glass is clipped into the screen's colours; the cloth of the sail reddens where less light comes through


if __name__ == "__main__":
    unittest.main()
