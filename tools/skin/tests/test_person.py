"""test_person.py - the people put together by tools/skin/person.py: their looks, and the features, the build and the prints on made up points."""
import inspect
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/skin"))
import build  # noqa: E402
import cook  # noqa: E402
import features  # noqa: E402
import keyed  # noqa: E402
import painted  # noqa: E402
import person  # noqa: E402

LOOKS = {p.stem: t for p in sorted((ROOT / "data/character").glob("*.toml")) for t in [cook.look_tables(p)] if "files" in t}


class Looks(unittest.TestCase):
    def test_every_table_and_every_value_is_known(self):
        for name, look in LOOKS.items():
            with self.subTest(name):
                self.assertLessEqual(set(look), person.TABLES)
                features.Face(**look["face"])
                build.Build(**look["build"])
                for mark in look.get("mark", []):
                    values = {k: v for k, v in mark.items() if k != "kind"}
                    inspect.signature(person.MARKS[mark["kind"]]).bind(None, None, **values)

    def test_every_motion_is_keyed(self):
        """A figure without these stands with its arms down, and the game says so only in the log."""
        for name, look in LOOKS.items():
            with self.subTest(name):
                names = []
                for file, some in look["motion"]["clips"]:
                    keys = keyed.read_motion(ROOT / "data/motion" / (file + ".toml"))
                    self.assertLessEqual(set(some.split(",")), set(keys))
                    names += some.split(",")
                self.assertLessEqual({"walk", "idle_l", "stand", "talk", "saved"}, set(names))

    def test_nobody_has_the_face_of_another(self):
        faces = [repr((look["files"]["body"], look["kin"], sorted(look["face"].items()))) for look in LOOKS.values()]
        self.assertEqual(len(set(faces)), len(faces))


class Way(features.Way):
    """The way of a face 0.2 m high whose eyes, nose and mouth are at made up places."""

    def __init__(self, face):
        self.face, self.high, self.wide = face, 0.2, 0.08
        self.eyes, self.half = [(-1, np.array([-0.03, 1.5, 0.05])), (1, np.array([0.03, 1.5, 0.05]))], np.array([0.015, 0.01, 0.01])
        self.eye_y, self.mouth_y, self.chin_y, self.tip = 1.5, 1.44, 1.40, np.array([0.0, 1.47, 0.09])


class Features(unittest.TestCase):
    def setUp(self):
        self.points = np.random.default_rng(1).uniform((-0.08, 1.39, -0.05), (0.08, 1.6, 0.09), (200, 3))

    def test_a_face_as_it_is_stays(self):
        np.testing.assert_allclose(Way(features.Face())(self.points), self.points, atol=1e-12)

    def test_both_sides_alike(self):
        way = Way(features.Face(eye=(1.1, 0.7), tilt=-5, gap=0.01, nose=1.4, mouth=1.2, jaw=0.1, chin=0.04, cheek=-0.05))
        there, mirror = way(self.points), way(self.points * (-1, 1, 1))
        np.testing.assert_allclose(mirror, there * (-1, 1, 1), atol=1e-9)

    def test_a_blink_still_shuts(self):
        """The upper lid goes down onto the lower one; after the eye is made larger it still lands there."""
        way = Way(features.Face(eye=(1.2, 1.3), tilt=6))
        upper, lower = np.array([[0.03, 1.51, 0.06], [0.036, 1.508, 0.06]]), np.array([[0.03, 1.49, 0.06], [0.036, 1.492, 0.06]])
        blink = {"moves": [(k, list(d)) for k, d in enumerate(lower - upper)]}
        features.carry_expression(blink, np.arange(2), upper, way, np.ones(2))
        np.testing.assert_allclose(way(upper) + [d for _, d in blink["moves"]], way(lower), atol=1e-9)


class Build(unittest.TestCase):
    # name, parent, place: an adult of 1.70 m with the arms out
    BONES = [("hips", -1, (0, 0.96, 0)), ("chest", 0, (0, 1.15, 0)), ("upperChest", 1, (0, 1.25, 0)), ("neck", 2, (0, 1.40, 0)),
             ("head", 3, (0, 1.48, 0)), ("leftShoulder", 2, (0.03, 1.36, 0)), ("leftUpperArm", 5, (0.12, 1.36, 0)),
             ("leftLowerArm", 6, (0.36, 1.36, 0)), ("leftHand", 7, (0.60, 1.36, 0)), ("leftUpperLeg", 0, (0.08, 0.90, 0)),
             ("leftFoot", 9, (0.08, 0.08, 0)), ("J_Sec_L_Skirt", 9, (0.14, 0.80, 0))]

    def setUp(self):
        self.joints = [{"name": "root", "parent": -1}] + [{"name": n, "parent": p + 1} for n, p, _ in self.BONES]
        self.at = np.array([(0, 0, 0)] + [p for _, _, p in self.BONES], float)
        self.named = {j["name"]: k for k, j in enumerate(self.joints)}

    def built(self, b):
        table, hips = build.sizes(b, self.at, self.named, 1.70)
        limbs = [build.limb_of(self.joints, k) for k in range(len(self.joints))]
        size = np.array([table[limb] for limb in limbs], float)
        return table, build.new_places(self.joints, self.at, size, limbs, table, hips)

    def test_a_spring_goes_with_what_it_hangs_on(self):
        self.assertEqual(build.limb_of(self.joints, self.named["J_Sec_L_Skirt"]), "leg")

    def test_the_parts_make_up_the_height(self):
        table, new = self.built(build.Build(height=1.38, head=0.9, hips=0.545, foot=0.8, neck=0.74, torso=(0.7, 0.72)))
        self.assertAlmostEqual(new[self.named["head"]][1] + (1.70 - 1.48) * table["head"][1], 1.38)
        self.assertAlmostEqual(new[self.named["hips"]][1], 0.545 * 1.38)
        self.assertAlmostEqual(new[self.named["leftFoot"]][1], 0.08 * 0.8)      # the soles stay on the ground

    def test_the_file_s_own_build_moves_nothing(self):
        _, new = self.built(build.Build(height=1.70))
        np.testing.assert_allclose(new, self.at, atol=1e-12)


class Prints(unittest.TestCase):
    def test_a_print_is_not_drawn_out_on_the_shoulder(self):
        """Two points a cell apart are a cell apart in the plan, on cloth that faces ahead, to the side or up."""
        for normal, step in (((0, 0, 1), (0.05, 0, 0)), ((1, 0, 0), (0, 0, 0.05)), ((0, 1, 0), (0.05, 0, 0)), ((0, 1, 0), (0, 0, 0.05))):
            place = np.array([(0.1, 1.3, 0.02), np.add((0.1, 1.3, 0.02), step)])
            u, v = painted.plan(place, np.array([normal, normal], float), 0.05)
            self.assertAlmostEqual(np.hypot(u[1] - u[0], v[1] - v[0]), 1.0)


if __name__ == "__main__":
    unittest.main()
