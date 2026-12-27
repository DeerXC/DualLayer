"""Tests of dress.py: python -m unittest discover tools/skin/tests"""
import io
import math
import pathlib
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import dress  # noqa: E402


def joint(name, parent, place):
    return {"name": name, "parent": parent, "local": np.vstack((np.eye(3), place)), "inverse": np.vstack((np.eye(3), -np.array(place, float)))}


def figure(chest=1.2):
    """A tube of a skirt from 1.0 down to 0.4 m whose hem rises to 0.5 m behind, and a square of a blouse at the height of the joint `chest`."""
    turns = np.linspace(-math.pi, math.pi, 25)
    rows = [np.stack([0.2 * np.sin(turns), low, 0.2 * np.cos(turns)], 1) for low in (np.full(25, 1.0), 0.45 - 0.05 * np.cos(turns))]
    a = np.arange(24)
    tube = np.concatenate((np.stack([a, a + 1, a + 25], 1), np.stack([a + 1, a + 26, a + 25], 1)))
    square = np.array([[0.0, 0.0, 0.1], [0.1, 0.0, 0.1], [0.1, 0.1, 0.1], [0.0, 0.1, 0.1]]) + [0, chest, 0]
    places = np.concatenate((*rows, square)).astype(np.float32)
    n = len(places)
    indices = np.concatenate((tube, np.array([[0, 1, 2], [0, 2, 3]]) + 50)).reshape(-1).astype(np.uint32)
    ids = np.zeros((n, 4), np.uint8)
    ids[50:, 0] = 1
    toon = {"shade_image": 0}
    return {"positions": places, "normals": np.tile(np.array([0, 0, 1], np.float32), (n, 1)), "tangents": np.zeros((n, 4), np.float32),
            "uvs": np.concatenate((np.stack([np.tile(np.linspace(0, 1, 25), 2), np.repeat([0.0, 0.8], 25)], 1), square[:, :2] - [0, chest] + [0, 0.85])).astype(np.float32),
            "joint_ids": ids, "weights": np.tile(np.array([255, 0, 0, 0], np.uint8), (n, 1)), "indices": indices, "springs": [], "colliders": [],
            "expressions": [], "parts": [{"material": 0, "first": 0, "count": 144}, {"material": 1, "first": 144, "count": 6}],
            "materials": [{"name": "Skirt", "body": False, "image": 0, "toon": toon}, {"name": "Blouse", "body": False, "image": 0, "toon": toon}],
            "joints": [joint("hips", -1, [0, 1, 0]), joint("chest", 0, [0, chest, 0])]
            + [joint(s + p, 0, [x, y, 0]) for s, x in (("left", -0.1), ("right", 0.1)) for p, y in (("LowerLeg", 0.5), ("Foot", 0.1))]}


class Dress(unittest.TestCase):
    def test_the_upper_half_of_a_dress_is_cut_off(self):
        f = figure()
        f["positions"][:25, 1] = 1.4                                             # the tube's triangles have their middles at 0.7 and 1.1
        dress.crop(f, "Skirt", 1.0)
        self.assertEqual([p["count"] for p in f["parts"]], [72, 6])
        self.assertLess(f["positions"][f["indices"][:72].reshape(-1, 3)].mean(1)[:, 1].max(), 1.0)

    def test_a_garment_goes_where_the_joints_of_this_figure_are(self):
        f, other = figure(), figure(chest=1.5)
        images = [(b"own", "png")]
        said = dress.take(f, images, other, [(b"theirs", "png")], "Blouse", name="Top")
        self.assertIn("2 triangles", said)
        self.assertEqual(f["materials"][-1]["name"], "Top")
        self.assertEqual(images[f["materials"][-1]["image"]][0], b"theirs")
        np.testing.assert_allclose(f["positions"][-4:], f["positions"][50:54], atol=1e-5)    # 0.3 m lower than in its own file
        np.testing.assert_allclose(other["positions"][50, 1], 1.5, atol=1e-6)                # which is only read

    def test_what_is_taken_off_leaves_nothing_behind(self):
        f = figure()
        dress.undress(f, ["Blouse"], [])
        self.assertEqual([m["name"] for m in f["materials"]], ["Skirt"])
        self.assertEqual((len(f["positions"]), len(f["indices"])), (50, 144))
        with self.assertRaises(ValueError):
            dress.undress(f, ["Blouse"], [])

    def test_a_sash_is_laid_level_outside_of_what_is_under_it(self):
        f = figure(chest=0.9)
        f["positions"][:25, 1], f["positions"][25:50, 1] = 0.9, 0.8
        f["positions"][:50] *= [0.7, 1, 0.7]                                     # the arms, farther out, are left out of it
        f["materials"][0]["name"] = "Sash"
        dress.belt(f, "Sash", 0.8, 0.9, 0.01, ["Blouse"])
        part = next(p for p in f["parts"] if f["materials"][p["material"]]["name"] == "Sash")
        place = f["positions"][np.unique(f["indices"][part["first"]:part["first"] + part["count"]])]
        np.testing.assert_allclose([place[:, 1].min(), place[:, 1].max()], [0.8, 0.9], atol=1e-6)
        r = np.hypot(place[:, 0], place[:, 2])
        self.assertGreater(r[np.abs(place[:, 1] - 0.85) < 0.03].min(), 0.14)
        self.assertEqual(len(f["positions"]), len(place) + 4)                    # nothing is left of the old one

    def test_a_sash_has_its_line_and_its_gleam(self):
        f = figure()
        plain = io.BytesIO()
        Image.new("RGBA", (64, 64), (9, 9, 9, 255)).save(plain, "PNG")
        images = [(plain.getvalue(), "png")]
        f["materials"][1]["toon"] = {}
        dress.paint(f, images, None, "Skirt", 64, "0000FF", line=[0.05, "FFFFFF"], sheen=[0.2, 0.1, 0.1], relief=0.1)
        picture = np.asarray(Image.open(io.BytesIO(images[0][0])).convert("RGB")).astype(int)
        up = 1.0 - np.arange(64) / 64 / 0.8 * 0.6                                             # ahead, where the hem is at 0.4 m
        white = picture[:, 32, 0] > 200
        self.assertTrue(white[np.abs(up - 0.7) < 0.03].all())
        self.assertFalse(white[(np.abs(up - 0.7) > 0.08) & (up > 0.42)].any())
        toon = f["materials"][0]["toon"]
        self.assertEqual((toon["normal_image"], toon["matcap_image"], toon["matcap"]), (1, 2, [0.2, 0.1, 0.1]))

    def test_the_feathers_stand_in_columns(self):
        """All of one size, the next column the other way round, and those of a sleeve run on from those of the body."""
        y, x = np.mgrid[0:300, 0:400] / 1000
        body = dress.arrows(np.stack([x * 0.4, y + 1.0, np.zeros_like(x)], -1), 0.04)
        sleeve = dress.arrows(np.stack([0.2 + x * 0.4, np.full_like(x, 1.2), y - 0.3], -1), 0.04)
        for picture, start in ((body, 0.0), (sleeve, 0.2)):
            across = start + x[0] * 0.4
            np.testing.assert_allclose(picture[120:240], picture[:120], atol=0.02)                # a feather and its gap: three widths
            one, other = (np.abs(across - at).argmin() for at in (start + 0.04 * (start == 0) , start + 0.04 * (1 + (start == 0))))
            self.assertAlmostEqual(picture[:240, one].mean(), picture[:240, other].mean(), places=2)
            self.assertGreater(np.abs(picture[:, one] - picture[:, other]).mean(), 0.2)

    def test_the_ends_of_a_bow_swing_before_the_skirt(self):
        f = figure(chest=0.9)
        f["materials"][0]["name"] = "Sash"
        dress.bow(f, "Sash", [0.0, 0.8], 0.07, 0.3, 0.03, 0.1)
        self.assertEqual([s["name"] for s in f["springs"]], [dress.TIED] * 2)
        for s in f["springs"]:
            a = f["colliders"][s["colliders"][0]]
            base = np.array(f["joints"][a["joint"]]["inverse"][3])                             # no joint of the figure is turned
            head, tail = (np.array(a[k]) - base for k in ("offset", "tail"))
            for j in s["joints"]:                                                            # at rest each hangs clear of what it is to lie on
                at = np.array(j["tail"]) - f["joints"][j["joint"]]["inverse"][3]
                way = np.clip(np.dot(at - head, tail - head) / np.dot(tail - head, tail - head), 0, 1)
                self.assertGreater(np.linalg.norm(at - head - way * (tail - head)), a["radius"] + j["hit_radius"])
        self.assertTrue((f["weights"].astype(int).sum(1) == 255).all())
        self.assertLessEqual(f["uvs"][:50, 1].max(), 1 - dress.TIE)                          # the picture of the sash keeps out of that of the bow

    def test_a_drawn_fold_stands_up_in_the_normal_map(self):
        share = np.ones((32, 32))
        share[:, 16:] = 1.1                                                      # lighter to the right: the ground rises there
        n = dress.slopes(share, 0.5)[16, 15].astype(float) / 127.5 - 1
        self.assertLess(n[0], -0.1)
        self.assertLess(abs(n[1]), 0.01)
        self.assertGreater(n[2], 0.5)

    def test_a_round_sleeve_becomes_a_flat_bag(self):
        f = figure()
        turns = np.linspace(0, 2 * math.pi, 17)[:-1]
        rings = [np.stack([np.full(16, x), 1.2 + 0.1 * np.sin(turns), -0.05 + 0.1 * np.cos(turns)], 1) for x in (0.1, 0.25, 0.4, 0.6)]
        one = np.concatenate((*rings, [[0.6, 1.2, -0.05]]))
        a = np.arange(16)
        b = (a + 1) % 16
        tube = np.concatenate([np.concatenate((np.stack([a, b, b + 16], 1), np.stack([a, b + 16, a + 16], 1))) + 16 * k for k in range(3)])
        tri = np.concatenate((tube, np.stack([np.full(16, 64), 48 + a, 48 + b], 1)))
        both = np.concatenate((one, one * [-1, 1, 1]))
        f["joints"] += [joint(s + p, 0, [x * way, 1.2, 0]) for s, way in (("left", -1), ("right", 1)) for p, x in (("UpperArm", 0.1), ("LowerArm", 0.3), ("Hand", 0.55))]
        f["materials"].append({**f["materials"][1], "name": "Sleeve"})
        weights = np.zeros((130, len(f["joints"])))
        weights[:, 1] = 1
        dress.append(f, 2, both, np.tile([0.0, 1, 0], (130, 1)), np.random.default_rng(1).random((130, 2)), weights, np.concatenate((tri, tri + 65)))
        f["springs"] = [{"name": "Hair", "joints": [], "colliders": []}]
        dress.sleeves(f, "Sleeve", start=0.2, eases=0.1, drop=0.35, over=0.05, thick=[0.05, 0.01], deep=0.15)
        hair = f["springs"].pop(0)
        self.assertEqual([f["joints"][f["colliders"][k]["joint"]]["name"] for k in hair["colliders"]], ["leftUpperArm", "leftLowerArm", "rightUpperArm", "rightLowerArm"])
        np.testing.assert_allclose(f["colliders"][1]["tail"], [-0.25, 0, 0], atol=1e-6)
        chains = {s["name"]: s["joints"][0]["joint"] for s in f["springs"]}
        self.assertEqual(sorted(chains), ["SleeveLeft", "SleeveRight"])
        free = np.array([[(f["weights"][:, k] * (f["joint_ids"][:, k] == j)).astype(int) for k in range(4)] for j in chains.values()]).sum((0, 1))
        run = np.nonzero(free)[0]
        self.assertEqual((run[-1] - run[0] + 1, run[-1] + 1), (len(run), len(f["positions"])))    # one run, the last
        self.assertTrue((f["weights"].astype(int).sum(1) == 255).all())
        place = f["positions"][run]
        bag = place[(np.abs(place[:, 0]) > 0.35) & (free[run] == 255)]
        self.assertAlmostEqual(bag[:, 2].min(), -0.35, places=3)
        self.assertAlmostEqual(bag[:, 2].max(), 0.05, places=3)
        self.assertLess(np.abs(bag[:, 1] - 1.2).max(), 0.0501)
        self.assertLess(np.abs(bag[bag[:, 2] < -0.34][:, 1] - 1.2).max(), 0.012)
        self.assertTrue(np.isclose(place, [0.45, 1.2, 0], atol=1e-4).all(1).any())                 # the inside of the mouth
        for part in f["parts"]:                                                  # nothing of the lining stands out of the bag
            if f["materials"][part["material"]]["name"] == "Sleeve":
                lining = f["indices"][part["first"]:part["first"] + part["count"]].reshape(-1, 3)[-32 * (2 * dress.RINGS - 1):]
        inner = f["positions"][np.unique(lining)]
        self.assertGreater(len(inner), 32 * (dress.RINGS - 1))
        self.assertTrue((np.abs(inner[:, 1] - 1.2) <= np.interp(-inner[:, 2], (0.07, 0.35), (0.0501, 0.0101))).all())
        with self.assertRaises(ValueError):
            dress.sleeves(f, "Skirt", 0.2, 0.1, 0.35, 0.05, [0.05, 0.01], 0.15)

    def test_an_unknown_key_is_an_error(self):
        with self.assertRaises(ValueError):
            dress.add(figure(), [], {"off": [], "keep": [], "wear": 1}, None)


if __name__ == "__main__":
    unittest.main()
