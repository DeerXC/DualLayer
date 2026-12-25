import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import legs  # noqa: E402


def tube(top=0.9):
    """A leg on each side: rings of radius 5 cm round bones from the ankle (0.1) over the knee (0.5) to the hip (0.9)."""
    joints, positions, normals, ids, indices = [], [], [], [], []
    for side, x in (("left", -0.1), ("right", 0.1)):
        for name, y in (("UpperLeg", 0.9), ("LowerLeg", 0.5), ("Foot", 0.1)):
            inverse = np.vstack([np.eye(3), [-x, -y, 0.0]])
            joints.append({"name": side + name, "inverse": inverse})
        first = len(joints) - 3
        for y in np.linspace(0.1, top, 33):
            for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
                positions.append([x + 0.05 * np.cos(a), y, 0.05 * np.sin(a)])
                normals.append([np.cos(a), 0.0, np.sin(a)])
                ids.append([first if y >= 0.5 else first + 1, 0, 0, 0])
                indices.append(len(indices))
    return {"joints": joints, "positions": np.array(positions), "normals": np.array(normals), "joint_ids": np.array(ids),
            "weights": np.tile([1.0, 0, 0, 0], (len(ids), 1)), "indices": np.array(indices),
            "parts": [{"material": 0, "first": 0, "count": len(indices)}], "materials": [{"body": True}]}


class LegsTest(unittest.TestCase):
    GIRTH = [[0.1, 1.0], [0.6, 0.9], [1.2, 1.05], [1.8, 1.0]]

    def radius(self, cooked, y):
        p = cooked["positions"][np.isclose(cooked["positions"][:, 1], y) & (cooked["positions"][:, 0] < 0)]
        return np.hypot(p[:, 0] + 0.1, p[:, 2])

    def test_girth_at_its_places(self):
        cooked = tube()
        before = cooked["positions"].copy()
        self.assertGreater(legs.shape(cooked, self.GIRTH), 0)
        np.testing.assert_allclose(cooked["positions"][:, 1], before[:, 1])            # no vertex goes up or down
        np.testing.assert_allclose(self.radius(cooked, 0.1), 0.05)                     # the ankle and the hip as they were
        np.testing.assert_allclose(self.radius(cooked, 0.9), 0.05)
        thick, slope = legs.share_at(np.array([0.6, 1.2, 0.35]), self.GIRTH)
        np.testing.assert_allclose(thick, [0.9, 1.05, 0.95])
        np.testing.assert_allclose(slope[:2], 0, atol=1e-9)

    def test_normals_stay_square_to_the_surface(self):
        cooked = tube()
        legs.shape(cooked, self.GIRTH)
        p, n = cooked["positions"][:33 * 12].reshape(33, 12, 3), cooked["normals"][:33 * 12].reshape(33, 12, 3)
        np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1)
        up = p[2:] - p[:-2]                                                            # along the leg, by the ring over and under
        self.assertLess(np.abs((up / np.linalg.norm(up, axis=2, keepdims=True) * n[1:-1]).sum(2)).max(), 0.015)  # 0.012 where the thigh's inner side stops at its own width

    def test_a_thigh_never_grows_toward_the_other(self):
        cooked = tube()
        before = cooked["positions"].copy()
        legs.shape(cooked, [[1.0, 1.0], [1.4, 1.25], [1.9, 1.0]])
        inner = np.abs(before[:, 0]) < 0.1 - 1e-6
        np.testing.assert_allclose(cooked["positions"][inner, 0], before[inner, 0])
        ring = np.isclose(before[:, 1], 0.65, atol=0.007) & ~inner                     # and the other half of it does
        self.assertGreater(np.abs(cooked["positions"][ring, 0]).max(), 0.16)

    def test_a_table_that_makes_no_sense(self):
        for bad in ([[0, 1]], [[1, 1], [0, 1]], [[0, 0.2], [1, 1]]):
            with self.assertRaises(ValueError):
                legs.share_at(np.array([0.5]), bad)


if __name__ == "__main__":
    unittest.main()
