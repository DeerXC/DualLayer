"""Tests of tools/skin/carry.py: the camera and its strap (python -m unittest discover -s tools/skin/tests)."""
import io
import pathlib
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import carry  # noqa: E402


def barrel():
    """A torso as a barrel, 0.12 m of radius from y 0.8 to 1.5 with a hollow waist, on the joints of one, facing +z."""
    names = ["Root", "hips", "spine", "upperChest", "leftShoulder", "leftUpperArm"]
    height = [0.0, 0.9, 1.1, 1.25, 1.4, 1.4]
    joints = []
    for k, (name, y) in enumerate(zip(names, height)):
        parent = -1 if k == 0 else (3 if name == "leftShoulder" else k - 1)
        local = np.vstack((np.eye(3), (0, y - (height[parent] if parent >= 0 else 0), 0)))
        joints.append({"parent": parent, "name": name, "local": local, "inverse": np.vstack((np.eye(3), (0, -y, 0)))})
    rows, turns = 29, 24
    p, ids = [], []
    for y in np.linspace(0.8, 1.5, rows):
        r = 0.12 - (0.03 if 1.0 < y < 1.2 else 0.0)
        for a in np.linspace(0, 2 * np.pi, turns, endpoint=False):
            p.append((r * np.cos(a), y, r * np.sin(a)))
            ids.append((1 if y < 1.0 else 2 if y < 1.2 else 3, 0, 0, 0))
    i = []
    for r in range(rows - 1):
        for t in range(turns):
            a, b = r * turns + t, r * turns + (t + 1) % turns
            i += [a, b, a + turns, b, b + turns, a + turns]
    p = np.array(p)
    n = len(p)
    weights = np.zeros((n, 4), np.uint8)
    weights[:, 0] = 255
    return {"joints": joints, "materials": [{"toon": {"outline_width": 0.002}, "alpha": 0, "image": -1}], "parts": [{"material": 0, "first": 0, "count": len(i)}],
            "positions": p, "normals": p * (1.0, 0.0, 1.0), "tangents": np.zeros((n, 4)), "uvs": np.zeros((n, 2)),
            "joint_ids": np.array(ids, np.uint8), "weights": weights, "indices": np.array(i, np.uint32),
            "springs": [], "colliders": []}


class Carry(unittest.TestCase):
    def test_a_line_is_eased_over_the_cloth(self):
        cloth = np.full(90, 0.10)
        cloth[40:44] = 0.08                                                             # a fold: the strap passes over it
        cloth[60:62] = 0.11                                                             # a seam: it rises beside it
        line = carry.draped(cloth, 40)
        self.assertTrue((line >= cloth).all())
        self.assertGreater(line[42], 0.09)
        self.assertGreater(line[59], 0.105)
        self.assertAlmostEqual(line[10], 0.10, places=4)                                # and lies on the rest

    def test_the_strap_lies_on_the_cloth(self):
        """Off the ends it is nowhere in the cloth and nowhere far off it, but over the edges of the hollow waist."""
        body = barrel()
        mesh, _, _ = carry.strap(body, [])
        band = np.array(mesh.p).reshape(-1, 4, 3)
        wide = np.linalg.norm(band[:, 3] - band[:, 0], axis=1)
        inner = band[np.abs(wide - carry.THICK) < 0.0008].reshape(-1, 3)                # the rims reach down to the cloth
        inner = inner[inner[:, 1] > 1.22]
        self.assertGreater(len(inner), 20)
        r = np.hypot(inner[:, 0], inner[:, 2])
        self.assertGreater(r.min(), 0.12 * np.cos(np.pi / 24) - 1e-6)
        self.assertLess(np.median(r), 0.12 + 0.012)
        flat = wide[(wide > carry.WIDTH - 0.0015) & (wide < carry.WIDTH + 0.0005)]
        self.assertGreater(len(flat), 60)                                               # one width all along

    def test_a_clear_cloth_is_none(self):
        body = barrel()
        body["materials"][0].update(alpha=1, image=0)
        for level, all_seen in ((0, False), (255, True)):
            data = io.BytesIO()
            Image.new("RGBA", (4, 4), (9, 9, 9, level)).save(data, "PNG")
            self.assertEqual(carry.seen(body, [(data.getvalue(), "png")]).all(), all_seen)

    def test_the_figure_carries_it(self):
        body, images = barrel(), []
        before = len(body["positions"])
        carry.add(body, images)
        new = slice(before, None)
        self.assertEqual(len(images), 3)
        self.assertTrue(all(data.startswith(b"\x89PNG") for data, _ in images))
        self.assertTrue((body["weights"][new].astype(int).sum(1) == 255).all())
        self.assertEqual(body["indices"].max() + 1, len(body["positions"]))
        self.assertEqual([j["name"] for j in body["joints"][-1:]], ["camera"])
        self.assertEqual(body["springs"][-1]["joints"][0]["joint"], len(body["joints"]) - 1)
        np.testing.assert_allclose(np.linalg.norm(body["normals"][new], axis=1), 1.0, atol=1e-6)
        # the strap never moves with an arm, and the camera moves with its own joint alone
        arm = [j["name"] for j in body["joints"]].index("leftUpperArm")
        self.assertFalse(((body["joint_ids"][new] == arm) & (body["weights"][new] > 0)).any())

    def test_faces_look_outward(self):
        """Every face is clockwise seen from outside: cross(b - a, c - a) along the normal in the left-handed world."""
        mesh = carry.camera()
        p, n = np.array(mesh.p), np.array(mesh.n)
        t = np.array(mesh.i).reshape(-1, 3)
        flat = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        self.assertTrue(((flat * n[t[:, 0]]).sum(1) >= -1e-12).all())


if __name__ == "__main__":
    unittest.main()
