"""test_cast.py - the shade painted into the textures (tools/skin/cast.py): a small roof over a square, a stroke on it, a
spot.

    python -m unittest discover -s tools/skin/tests
"""
import io
import pathlib
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import cast  # noqa: E402

SIZE = 100


def scene(roof_at=0.03):
    """A square of 10 cm that faces +z ("Wall", its texture upright on it) and a roof 2 cm deep over its top ("Roof")."""
    wall = [[-0.05, 0.0, 0.0], [0.05, 0.0, 0.0], [0.05, 0.1, 0.0], [-0.05, 0.1, 0.0]]
    roof = [[-0.05, 0.1, roof_at - 0.02], [0.05, 0.1, roof_at - 0.02], [0.05, 0.1, roof_at], [-0.05, 0.1, roof_at]]
    data = io.BytesIO()
    Image.new("RGBA", (SIZE, SIZE), (200, 200, 200, 255)).save(data, "PNG")
    cooked = {"positions": np.array(wall + roof, np.float32),
              "normals": np.array([[0, 0, 1]] * 4 + [[0, 1, 0]] * 4, np.float32),
              "uvs": np.array([[0, 1], [1, 1], [1, 0], [0, 0]] * 2, np.float32),
              "indices": np.array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]),
              "materials": [{"name": "Wall", "image": 0}, {"name": "Roof", "image": 1}],
              "parts": [{"material": 0, "first": 0, "count": 6}, {"material": 1, "first": 6, "count": 6}]}
    return cooked, [(data.getvalue(), "png")] * 2


class Shadows(unittest.TestCase):
    def test_the_roof_throws_as_far_down_as_the_light_is_steep(self):
        cooked, images = scene()
        share, used = cast.shadow(cooked, images, "Wall", "Roof", [0, 1, 1], 0.2, 0.0005)
        self.assertTrue(used.all())
        self.assertGreater(share[20, 50], 0.9)          # 2 cm under a roof whose edge is 3 cm out, light at 45 degrees
        self.assertLess(share[40, 50], 0.1)             # 4 cm under it the light comes in
        near, _ = cast.shadow(cooked, images, "Wall", "Roof", [0, 1, 1], 0.02, 0.0005)
        self.assertLess(near[20, 50], 0.1)              # further off than the shadow reaches
        behind, _ = cast.shadow(cooked, images, "Wall", "Roof", [0, 1, -1], 0.2, 0.0005)
        self.assertEqual(behind.max(), 0.0)             # turned from the light

    def test_a_line_round_the_body_shades_all_over_it(self):
        cooked, images = scene()
        # the axis is 5 cm behind the wall, so the wall's middle is straight ahead and its edge 45 degrees aside
        cooked["positions"][:, 2] += 0.05
        share, _ = cast.under(cooked, images, "Wall", [[0, 0.03], [45, 0.07]], 0.0, 0.0005)
        self.assertGreater(share[60, 50], 0.9)          # 4 cm up in the middle, over the line
        self.assertLess(share[75, 50], 0.1)             # 2.5 cm up, under it
        self.assertLess(share[40, 97], 0.1)             # 6 cm up at the edge, where the line is higher
        self.assertGreater(share[25, 2], 0.9)           # 7.5 cm up at the other edge: the same on both sides

    def test_the_picture_is_darkened_there_alone(self):
        cooked, images = scene()
        cast.paint(cooked, images, [{"on": "Wall", "by": "Roof", "ways": [[0, 1, 1]], "far": 0.2, "soft": 0.0005,
                                     "above": 0.085, "colour": [0.5, 0.5, 0.5]}])
        out = cast.picture(images, 0)
        self.assertLess(out[10, 50, 0], 160)
        self.assertEqual(out[20, 50, 0], 200)           # under the height it ends at
        self.assertEqual(cast.picture(images, 1)[10, 50, 0], 200)

    def test_what_is_worn_leaves_a_picture_without_its_shade(self):
        cooked, images = scene()
        fold = {"on": "Wall", "side": "front", "folds": [[0.02, -0.04, 0.02, 0.04, 0.02]], "colour": [0.5, 0.5, 0.5]}
        roof = {"on": "Wall", "by": "Roof", "ways": [[0, 1, 1]], "far": 0.2, "soft": 0.0005, "colour": [0.5, 0.5, 0.5]}
        bare = cast.paint_worn(cooked, images, [roof, fold], "Roof")
        self.assertEqual(list(bare), [0])               # the wall's picture alone was in the roof's shade
        without = cast.picture([bare[0]], 0)
        self.assertEqual(without[10, 50, 0], 200)
        self.assertLess(cast.picture(images, 0)[10, 50, 0], 160)
        self.assertLess(without[60:95].min(), 195)      # the fold is there in both


class Drawn(unittest.TestCase):
    def test_a_fold_runs_out_to_a_point_on_one_side_of_the_figure(self):
        cooked, images = scene()
        line = [[0.02, -0.04, 0.05, 0.04, 0.05]]
        share, _ = cast.fold(cooked, images, "Wall", "front", line)
        dark = (share > 0.3).sum(0)
        self.assertGreater(dark[20], 2 * dark[80])
        self.assertEqual(dark[97], 0)
        self.assertEqual(cast.fold(cooked, images, "Wall", "back", line)[0].max(), 0.0)

    def test_a_mask_is_carried_past_the_seam(self):
        cooked, _ = scene()
        cooked["uvs"] = cooked["uvs"] * 0.5                         # the wall in the first quarter of the picture
        mask = np.zeros((SIZE, SIZE, 3), np.uint8)
        mask[:50, :50] = 200
        out = cast.past_seams(cooked, "Wall", mask, 4)
        self.assertEqual((out[20, 52, 0], out[20, 60, 0], out[20, 20, 0]), (200, 0, 200))


if __name__ == "__main__":
    unittest.main()
