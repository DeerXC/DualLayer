"""Tests of the tights' mask, tools/skin/tights.py, from the project root:  python -m unittest discover -s tools/skin/tests

They build a synthetic pair: a bare texture of skin tones and a white one laid over it by a known opacity (a leg of
full tights, a knee where they are 0.6 thick, a faint fringe of one pixel at 0.1, nothing outside), each rounded to 8
bits as a PNG would be. The opacity comes back from the pair; R is full on the leg and the knee, a part on the fringe
and 0 outside; G is 0 on the even leg and 0.4 on the knee; a pale skin with no room to whiten gives nothing; textures
of two sizes, or a white texture darker than the bare one, are refused; the file written reads back as the mask; a
16-bit picture is refused, and the command line refuses a missing file in one line, without writing a mask.
"""
import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import tights  # noqa: E402


def pair():
    """(white, bare, a): 64 x 64 textures, 0 .. 1, and the opacity that made them."""
    h, w = 64, 64
    y, x = np.mgrid[0:h, 0:w]
    bare = np.zeros((h, w, 3))
    bare[..., 0] = 0.85 + 0.1 * x / w  # skin tones, warmer to the right
    bare[..., 1] = 0.62 + 0.1 * y / h
    bare[..., 2] = 0.55
    a = np.zeros((h, w))
    a[8:56, 16:40] = 1.0                                 # the leg
    a[(y - 32) ** 2 + (x - 28) ** 2 < 36] = 0.6         # the knee, a circle of radius 6
    a[8:56, 15] = 0.1                                    # the faint fringe of an anti-aliased edge
    white = bare + a[..., None] * (1.0 - bare)
    eight_bits = lambda image: np.round(image * 255.0) / 255.0  # noqa: E731
    return eight_bits(white), eight_bits(bare), a


class Tights(unittest.TestCase):
    def test_opacity_comes_back(self):
        white, bare, a = pair()
        self.assertLess(np.abs(tights.opacity(white, bare) - a).max(), 0.03)

    def test_where_and_thinning(self):
        white, bare, _ = pair()
        m = tights.mask(white, bare)
        self.assertGreater(m[10, 20, 0], 0.99)      # the leg
        self.assertGreater(m[32, 28, 0], 0.99)      # the knee, tights too
        self.assertTrue(0.2 < m[20, 15, 0] < 0.5)   # the fringe: a part
        self.assertEqual(m[4, 4, 0], 0.0)           # outside
        self.assertLess(m[10, 20, 1], 0.03)         # the even leg: not thinned
        self.assertAlmostEqual(m[32, 28, 1], 0.4, delta=0.03)  # the knee: 0.6 of the leg's thickness
        self.assertEqual(m[4, 4, 1], 0.0)
        self.assertEqual(float(np.abs(m[..., 2]).max()), 0.0)

    def test_sheer_tights_are_not_thinned(self):
        # tights painted at 0.2 everywhere (sheer, under WHERE_FULL): even, so nothing is thinned
        bare = np.full((8, 8, 3), 0.5)
        white = bare + 0.2 * (1.0 - bare)
        m = tights.mask(white, bare)
        self.assertGreater(float(m[..., 0].min()), 0.5)
        self.assertLess(float(m[..., 1].max()), 0.01)

    def test_pale_skin_gives_nothing(self):
        bare = np.ones((4, 4, 3))
        self.assertEqual(float(tights.opacity(bare, bare).max()), 0.0)
        # skin all but white: whitened by 0.002 it would read as tights of 1; too little room to tell, so none
        almost = np.full((4, 4, 3), 0.998)
        self.assertEqual(float(tights.opacity(np.ones((4, 4, 3)), almost).max()), 0.0)

    def test_refused(self):
        white, bare, _ = pair()
        with self.assertRaises(ValueError):
            tights.mask(white[:32], bare)
        with self.assertRaises(ValueError):
            tights.mask(bare * 0.5, bare)  # darker everywhere: not one body twice

    def test_file(self):
        white, bare, _ = pair()
        with tempfile.TemporaryDirectory() as folder:
            out = pathlib.Path(folder) / "mask.png"
            tights.write_rgb(tights.mask(white, bare), out)
            back = tights.read_rgb(out)
        self.assertEqual(back.shape, (64, 64, 3))
        self.assertGreater(back[10, 20, 0], 0.99)
        self.assertAlmostEqual(back[32, 28, 1], 0.4, delta=0.03)

    def test_unreadable(self):
        with tempfile.TemporaryDirectory() as folder:
            deep = pathlib.Path(folder) / "deep.png"
            Image.fromarray(np.full((4, 4), 30000, np.uint16)).save(deep)  # 16-bit grey: Pillow would clip it
            with self.assertRaises(ValueError):
                tights.read_rgb(deep)

    def test_refused_in_a_line(self):
        # a texture that is not there: main() says so in one line and returns 1, with no traceback and no mask
        with tempfile.TemporaryDirectory() as folder:
            missing = str(pathlib.Path(folder) / "missing.png")
            out = pathlib.Path(folder) / "mask.png"
            said = io.StringIO()
            argv = sys.argv
            sys.argv = ["tights.py", missing, missing, str(out)]
            try:
                with contextlib.redirect_stderr(said):
                    code = tights.main()
            finally:
                sys.argv = argv
            self.assertEqual(code, 1)
            self.assertEqual(len(said.getvalue().splitlines()), 1)
            self.assertTrue(said.getvalue().startswith("tights: "))
            self.assertIn("missing.png", said.getvalue())
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
