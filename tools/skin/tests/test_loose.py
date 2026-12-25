"""test_loose.py - cloth taken off the picture of a garment (tools/skin/loose.py), on a flat piece of cloth.

    python -m unittest discover -s tools/skin/tests
"""
import copy
import io
import pathlib
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import cook  # noqa: E402
import loose  # noqa: E402

CUT = dict(name="Flap", cloth="Tops", side="front", pieces=[[[-0.1, 1.3, 0.0, 1.3], [-0.1, 1.2, 0.0, 1.2]], [[0.0, 1.3, 0.1, 1.3], [0.0, 1.2, 0.1, 1.2]]],
           cells=[4, 6], lift=[0.001, 0.004], grow=0.006, chains=[[-0.05, 1.29, -0.05, 1.21], [0.05, 1.29, 0.05, 1.21]],
           hold=[[0.01, 0.03, 0.1, 1.3, 0.1, 1.2]], stiffness=0.5, drag=0.3, gravity=0.1, ball=0.2)


def picture():
    """White, with the flap painted red on it."""
    a = np.full((256, 256, 4), 255, np.uint8)
    a[64:128, 64:192] = (200, 30, 30, 255)                          # x -0.1 .. 0.1, y 1.3 .. 1.2
    data = io.BytesIO()
    Image.fromarray(a).save(data, "PNG")
    return data.getvalue()


def figure():
    """A square of cloth 0.4 m wide round y = 1.2, facing +z, on two joints: the lower half goes with the first."""
    n = 11
    x, y = np.meshgrid(np.linspace(-0.2, 0.2, n), np.linspace(1.4, 1.0, n))
    p = np.column_stack((x.ravel(), y.ravel(), np.full(n * n, 0.1)))
    tri = [t for r in range(n - 1) for c in range(n - 1) for k in (r * n + c,) for t in ((k, k + 1, k + n + 1), (k, k + n + 1, k + n))]
    ids, w = np.zeros((n * n, 4), np.uint8), np.zeros((n * n, 4), np.uint8)
    w[:, 0], ids[:, 0] = 255, p[:, 1] > 1.2
    eye = np.vstack((np.eye(3), np.zeros(3)))
    toon = {"shade_image": 0, "normal_image": -1, "emissive_image": -1}
    return {"joints": [{"parent": -1, "name": "Root", "local": eye, "inverse": eye}, {"parent": 0, "name": "chest", "local": eye, "inverse": eye}],
            "materials": [{"name": "A_Tops", "image": 0, "alpha": 0, "double": False, "toon": toon}],
            "parts": [{"material": 0, "first": 0, "count": 3 * len(tri)}], "indices": np.array(tri, np.uint32).ravel(),
            "positions": p.astype(np.float32), "normals": np.tile((0, 0, 1), (n * n, 1)).astype(np.float32),
            "tangents": np.tile((1, 0, 0, 1), (n * n, 1)).astype(np.float32),
            "uvs": np.column_stack(((p[:, 0] + 0.2) / 0.4, (1.4 - p[:, 1]) / 0.4)).astype(np.float32),
            "joint_ids": ids, "weights": w, "springs": [], "colliders": []}


class Flap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.images = figure(), [(picture(), "png")]
        cls.after = copy.deepcopy(cls.before)
        loose.add(cls.after, cls.images, [loose.Loose(**CUT)])
        cls.first = len(cls.before["positions"])
        cls.p = cls.after["positions"][cls.first:].astype(float)
        cls.own = np.where(cls.after["joint_ids"][cls.first:] >= 2, cls.after["weights"][cls.first:], 0).sum(1) / 255

    def test_the_garment_and_its_joints_stay(self):
        for key in ("positions", "normals", "uvs", "joint_ids", "weights"):
            np.testing.assert_array_equal(self.after[key][:self.first], self.before[key])
        self.assertEqual([j["name"] for j in self.after["joints"]], ["Root", "chest", "Flap0", "Flap1"])
        cook.check_bind(self.after)

    def test_held_above_free_below(self):
        self.assertEqual(self.own[self.p[:, 1] > 1.295].max(), 0.0)
        self.assertGreater(self.own[(self.p[:, 1] < 1.205) & (self.p[:, 0] < 0)].min(), 0.99)

    def test_a_stroke_holds_it(self):
        self.assertEqual(self.own[self.p[:, 0] > 0.095].max(), 0.0)

    def test_the_share_has_no_step(self):
        """Between two rows, 1.7 cm apart, less than a third of the whole way."""
        rows = np.stack(np.split(self.own, 2)).reshape(2, 7, 5)
        self.assertLess(np.abs(np.diff(rows, axis=1)).max(), 0.34)

    def test_the_sheets_meet(self):
        """The points on the seam are the same in both, with the same joints, so no gap opens."""
        rows = [np.nonzero(np.abs(self.p[k:k + 35, 0]) < 1e-9)[0] + k for k in (0, 35)]
        self.assertEqual(len(rows[0]), 7)
        for key in ("positions", "joint_ids", "weights"):
            a = self.after[key][self.first:]
            np.testing.assert_array_equal(a[rows[0]], a[rows[1]])

    def test_it_faces_out_a_little_off(self):
        height = self.p[:, 2] - 0.1
        self.assertAlmostEqual(height.min(), 0.001, places=5)
        self.assertAlmostEqual(height.max(), 0.004, places=5)
        t = self.after["positions"][self.after["indices"][self.after["parts"][-1]["first"]:].reshape(-1, 3)]
        self.assertTrue((np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] > 0).all())

    def test_the_ball_touches_the_low_end(self):
        for spring in self.after["springs"]:
            joint, ball = spring["joints"][0], self.after["colliders"][spring["colliders"][0]]
            tail = cook.bind_globals(self.after["joints"])[joint["joint"]][3] + joint["tail"]
            self.assertAlmostEqual(np.linalg.norm(tail - ball["offset"]), ball["radius"] + joint["hit_radius"], places=6)

    def test_the_picture_under_it_is_plain(self):
        garment, own = (np.asarray(Image.open(io.BytesIO(self.images[self.after["materials"][k]["image"]][0])).convert("RGB")) for k in (0, 1))
        self.assertGreater(garment[80:125, 70:186].min(), 250)
        np.testing.assert_array_equal(garment[66, 128], (200, 30, 30))                      # the strip under the held row stays
        self.assertLess(own[own.shape[0] // 2, own.shape[1] // 2, 1], 40)

    def test_a_wrong_table_is_refused(self):
        for wrong in ({"side": "left"}, {"bearer": "tail"}, {"pieces": [[[-0.5, 1.3, 0.5, 1.3], [-0.5, 1.2, 0.5, 1.2]]]}):
            with self.assertRaises(ValueError):
                loose.add(figure(), [(picture(), "png")], [loose.Loose(**{**CUT, **wrong})])


if __name__ == "__main__":
    unittest.main()
