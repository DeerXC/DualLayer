"""test_skirt.py - the pleated skirt and its cage (tools/skin/skirt.py), round a body made of two ovals.

    python -m unittest discover -s tools/skin/tests
"""
import dataclasses
import io
import pathlib
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import cook  # noqa: E402
import skirt  # noqa: E402

CUT = skirt.read_cut(cook.look_tables(pathlib.Path(__file__).resolve().parents[3] / "data/character/nagi.toml")["skirt"])


def tube(grow):
    turn = np.radians(np.arange(0, 360, 4.0))
    return np.concatenate([np.column_stack((0.12 * grow * np.sin(turn), np.full(len(turn), y), 0.09 * grow * np.cos(turn)))
                           for y in np.arange(0.68, 1.13, 0.01)])


class Skirt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = tube(1.0)
        cls.grid = skirt.sheet(CUT, tube(1.05), cls.body)
        cls.cage = skirt.cage(CUT, tube(1.05), cls.body)

    def test_the_cage_is_a_grid_outside_the_body(self):
        self.assertEqual(self.cage.shape, (len(CUT.rows), CUT.columns, 3))
        inside = (self.cage[..., 0] / 0.12) ** 2 + (self.cage[..., 2] / 0.09) ** 2
        self.assertGreater(inside.min(), 1.0)

    def test_the_folds_lie_under_the_next_pleat(self):
        """In every row under the band the fold is further round than the next crease, and under the face that begins there by
        half the depth or more: square to that face, as in an oval the way to the axis differs by itself from place to place."""
        hem = self.grid[-1].reshape(CUT.pleats, len(skirt.FACE) + 1, 3)
        way = np.arctan2(hem[..., 0], hem[..., 2] - CUT.hem[3])
        ahead = (way[:, -1] - np.roll(way[:, 0], -1) + np.pi) % (2 * np.pi) - np.pi
        self.assertTrue((ahead > 0).all())
        for k in range(skirt.BAND + 1, len(CUT.rows)):
            row = self.grid[k].reshape(CUT.pleats, len(skirt.FACE) + 1, 3)[..., [0, 2]]
            t = (CUT.rows[skirt.BAND] - CUT.rows[k]) / (CUT.rows[skirt.BAND] - CUT.rows[-1])
            crease, middle = np.roll(row[:, 0], -1, 0), np.roll(row[:, 1], -1, 0)
            along = (middle - crease) / np.linalg.norm(middle - crease, axis=1)[:, None]
            outward = np.column_stack((-along[:, 1], along[:, 0]))
            self.assertTrue((np.sum(outward * (crease - row.mean((0, 1))), 1) > 0).all())
            under = np.sum(outward * (crease - row[:, -1]), 1)
            self.assertGreater(under.min(), 0.5 * (CUT.depth[0] + (CUT.depth[1] - CUT.depth[0]) * t))

    def test_the_drawn_front_is_outward(self):
        p, n, uv, tri = skirt.faces(CUT, self.grid)
        cross = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        self.assertGreater((np.sum(cross * n[tri[:, 0]], 1) > 0).mean(), 0.95)
        faces = uv[:, 0] * CUT.pleats % 1 < 0.7                # the faces, without the ways back
        self.assertGreater(np.sum(n * p * (1, 0, 1), 1)[faces].mean(), 0.05)
        self.assertTrue(((uv >= 0) & (uv <= 1)).all())

    def test_a_line_of_waves_runs_on_over_the_pleats(self):
        cut = dataclasses.replace(CUT, stripes=(), colour=(0, 0, 0), waves=((CUT.pleats // 2, 0.80, 0.03, 0.006, (255, 255, 255)),))
        light = np.asarray(Image.open(io.BytesIO(skirt.picture(cut))).convert("L")) > 60
        up = cut.rows[0] - (np.arange(skirt.TALL) + 0.5) / skirt.TALL * (cut.rows[0] - cut.rows[-1])
        self.assertTrue(light.any(0).all())                                      # no gap anywhere round
        high = up[light.any(1)]
        self.assertAlmostEqual(high.min(), 0.794, delta=0.002)
        self.assertAlmostEqual(high.max(), 0.836, delta=0.002)

    def test_faces_and_folds_are_cut_the_same_way(self):
        p, n, uv, tri = skirt.faces(CUT, self.grid)
        ways = []
        for a, b in zip(tri[0::2], tri[1::2]):          # the two of a quad share its diagonal
            i, j = sorted(set(a) & set(b), key=lambda k: p[k][1])
            if p[j][1] < CUT.rows[skirt.BAND] - 1e-6:         # under the row in which the flat band becomes folds
                turn = np.arctan2(p[j][0], p[j][2]) - np.arctan2(p[i][0], p[i][2])
                ways.append(np.sign((turn + np.pi) % (2 * np.pi) - np.pi))
        self.assertEqual(len(ways), 3 * CUT.pleats * (len(CUT.rows) - 2 - skirt.BAND))
        self.assertEqual(set(ways), {ways[0]})

    def test_the_body_under_it_is_taken_out(self):
        square = [[0, 0.95, 0], [0.1, 0.95, 0], [0, 1.0, 0], [0, 0.85, 0]]      # a triangle under it, one that reaches out
        cooked = {"positions": np.array(square), "indices": np.array([0, 1, 2, 0, 1, 3, 0, 1, 2]),
                  "materials": [{"body": True}, {"body": False}],
                  "parts": [{"material": 0, "first": 0, "count": 6}, {"material": 1, "first": 6, "count": 3}]}
        skirt.hide(CUT, cooked)
        self.assertEqual(cooked["indices"].tolist(), [0, 1, 3, 0, 1, 2])
        self.assertEqual([(q["first"], q["count"]) for q in cooked["parts"]], [(0, 3), (3, 3)])


if __name__ == "__main__":
    unittest.main()
