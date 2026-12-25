"""test_kin.py - the mixed face (tools/skin/kin.py) and the cap (tools/skin/cap.py), on made up points."""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import cap  # noqa: E402
import cook  # noqa: E402
import kin  # noqa: E402

LOOK = pathlib.Path(__file__).resolve().parents[3] / "data/character/captain.toml"


def face(wide, lift=0.0, large=1.0):
    """A head: a skin 0.2 m high, `wide` times as wide, with a mouth, eyes and hair on it, and the body's skin along its lower edge."""
    y, x = [k.ravel() for k in np.mgrid[0:1:9j, -1:1:9j]]
    skin = np.column_stack((0.1 * wide * x, 1.4 + 0.2 * y, 0.05 - 0.04 * x ** 2))
    pieces = {"FaceMouth": skin[20:26], "Face_00_SKIN": skin, "EyeWhite": skin[[47, 48, 50, 51]], "Body_00_SKIN": skin[:9], "Hair_00_HAIR": skin[60:70] + (0, 0, 0.01)}
    p = np.concatenate(list(pieces.values())) * large + (0, lift, 0)
    parts, materials, first = [], [], 0
    for k, (name, q) in enumerate(pieces.items()):
        parts.append({"material": k, "first": first, "count": len(q)})
        materials.append({"name": name})
        first += len(q)
    return {"positions": p.astype(np.float32), "indices": np.arange(first), "parts": parts, "materials": materials,
            "joints": [{"name": "head"}]}


class Kin(unittest.TestCase):
    def test_the_same_face_elsewhere_and_larger_moves_nothing(self):
        one = face(1.0)
        before = one["positions"].copy()
        kin.mix(one, [(face(1.0, lift=0.3, large=1.2), 0.8)])
        np.testing.assert_allclose(one["positions"], before, atol=1e-5)

    def test_half_way_to_a_wider_face(self):
        one = face(1.0)
        kin.mix(one, [(face(1.2), 0.5)])
        skin = one["positions"][kin.points(one, "Face_00_SKIN")]
        self.assertAlmostEqual(np.abs(skin[skin[:, 1] > 1.5][:, 0]).max(), 0.11, places=4)
        self.assertAlmostEqual(np.abs(skin[skin[:, 1] < 1.401][:, 0]).max(), 0.10, places=4)     # the neck stays

    def test_the_hair_goes_with_the_skin(self):
        one = face(1.0)
        hair = kin.points(one, "HAIR")
        before = one["positions"][hair].copy()
        kin.mix(one, [(face(1.2), 1.0)])
        grown = one["positions"][hair][:, 0] / np.where(before[:, 0] == 0, 1, before[:, 0])
        self.assertTrue((grown[np.abs(before[:, 0]) > 0.05] > 1.1).all())

    def test_faces_of_two_meshes_are_refused(self):
        other = face(1.0)
        other["indices"] = other["indices"][1:] - 1
        other["parts"][0]["count"] -= 1
        with self.assertRaises(ValueError):
            kin.laid(face(1.0), other)


class TheCap(unittest.TestCase):
    def setUp(self):
        self.cut = cap.Cap(**cook.look_tables(LOOK)["cap"])

    def test_the_hair_is_under_the_band(self):
        dice = np.random.default_rng(1)
        hair = dice.uniform((-0.2, 0.0, -0.2), (0.2, 0.15, 0.2), (500, 3))
        pressed = cap.upright(self.cut, cap.press(self.cut, cap.tilted(self.cut, hair)))
        wide = np.hypot(pressed[:, 0] / self.cut.half[0], pressed[:, 2] / self.cut.half[1])
        self.assertLessEqual(wide.max(), 0.9501)
        self.assertLess(pressed[:, 1].max(), 0.064)

    def test_the_hair_below_is_shortened_and_no_more(self):
        low = np.array([[0.15, -0.05, 0.1], [0.0, -0.10, -0.08]])     # before the ears, at the nape
        there = cap.upright(self.cut, cap.press(self.cut, cap.tilted(self.cut, low)))
        before, nape = self.cut.locks
        np.testing.assert_allclose(there, low * [[1, before, 1], [1, nape, 1]], atol=1e-9)

    def test_the_peak_begins_at_the_band_and_goes_ahead_and_down(self):
        p, _ = cap.peak(self.cut)
        middle = p[np.abs(p[:, 0]) < 1e-6]
        self.assertAlmostEqual(middle[0, 2], self.cut.half[1], places=6)
        self.assertAlmostEqual(middle[-1, 2] - middle[0, 2], cap.PEAK[1], places=6)
        self.assertLess(middle[-1, 1], middle[0, 1])


if __name__ == "__main__":
    unittest.main()
