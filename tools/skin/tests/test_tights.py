"""Tests of the tights' mask, tools/skin/tights.py, from the project root:  python -m unittest discover -s tools/skin/tests

They build a synthetic pair: a bare texture of skin tones and a legwear one, the legwear's grey (59, 59, 59, as VRoid
paints it) laid over the skin by a known opacity (a leg of full tights, a knee where they are 0.6 thick, a faint fringe
of one pixel at 0.1, nothing outside), each rounded to 8 bits as a PNG would be. The grey is read back as the most
common changed colour; the opacity comes back from the pair, and from a pair painted pure white; R is full on the leg
and the knee, a part on the fringe and 0 outside; G is 0 on the even leg and 0.4 on the knee; a skin with no room
toward the colour gives nothing; textures of two sizes, a pair that does not differ, or a legwear texture moved away
from its colour, are refused; the file written reads back as the mask, with the colour read or given by --colour,
and a --colour the pair does not give makes the mask of that colour; a 16-bit picture and a bad --colour are refused, and the command line refuses a missing file in one line, without
writing a mask.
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


GREY = np.array([59.0, 59.0, 59.0]) / 255.0


def pair(colour=GREY):
    """(legwear, bare, a): 64 x 64 textures, 0 .. 1, the legwear's `colour` laid over the skin, and the opacity that
    made them."""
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
    legwear = bare + a[..., None] * (colour - bare)
    eight_bits = lambda image: np.round(image * 255.0) / 255.0  # noqa: E731
    return eight_bits(legwear), eight_bits(bare), a


class Tights(unittest.TestCase):
    def test_colour_read(self):
        legwear, bare, _ = pair()
        self.assertLess(np.abs(tights.legwear_colour(legwear, bare) - GREY).max(), 0.5 / 255.0)
        with self.assertRaises(ValueError):
            tights.legwear_colour(bare, bare)  # nothing painted in

    def test_opacity_comes_back(self):
        legwear, bare, a = pair()
        self.assertLess(np.abs(tights.opacity(legwear, bare, GREY) - a).max(), 0.03)
        white, bare, a = pair(np.ones(3))  # painted pure white: the same rule with C = 1
        self.assertLess(np.abs(tights.opacity(white, bare, np.ones(3)) - a).max(), 0.03)

    def test_where_and_thinning(self):
        legwear, bare, _ = pair()
        m = tights.mask(legwear, bare, GREY)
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
        legwear = bare + 0.2 * (GREY - bare)
        m = tights.mask(legwear, bare, GREY)
        self.assertGreater(float(m[..., 0].min()), 0.5)
        self.assertLess(float(m[..., 1].max()), 0.01)

    def test_no_room_gives_nothing(self):
        bare = np.ones((4, 4, 3))
        self.assertEqual(float(tights.opacity(bare, bare, np.ones(3)).max()), 0.0)
        # skin all but the legwear's grey: moved by 0.002 it would read as tights of 1; too little room, so none
        almost = np.full((4, 4, 3), GREY[0] + 0.002)
        self.assertEqual(float(tights.opacity(np.full((4, 4, 3), GREY[0]), almost, GREY).max()), 0.0)

    def test_refused(self):
        legwear, bare, _ = pair()
        with self.assertRaises(ValueError):
            tights.mask(legwear[:32], bare, GREY)
        with self.assertRaises(ValueError):
            tights.mask(np.minimum(bare * 1.1, 1.0), bare, GREY)  # lighter everywhere, away from the grey
        with self.assertRaises(ValueError):
            tights.mask(bare * 0.5, bare, np.ones(3))  # darker everywhere, away from white

    def run_main(self, *args):
        """main() with these arguments: (return code, what it said on stderr)."""
        said = io.StringIO()
        argv = sys.argv
        sys.argv = ["tights.py"] + [str(arg) for arg in args]
        try:
            with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
                code = tights.main()
        finally:
            sys.argv = argv
        return code, said.getvalue()

    def test_file(self):
        legwear, bare, _ = pair()
        with tempfile.TemporaryDirectory() as folder:
            folder = pathlib.Path(folder)
            tights.write_rgb(legwear, folder / "legwear.png")
            tights.write_rgb(bare, folder / "bare.png")
            for given in ([], ["--colour", "59,59,59"]):  # the colour read, and given
                out = folder / "mask.png"
                code, _ = self.run_main(folder / "legwear.png", folder / "bare.png", out, *given)
                self.assertEqual(code, 0)
                back = tights.read_rgb(out)
                self.assertEqual(back.shape, (64, 64, 3))
                self.assertGreater(back[10, 20, 0], 0.99)
                self.assertAlmostEqual(back[32, 28, 1], 0.4, delta=0.03)
                out.unlink()
            # a colour the pair does not give (black, darker than its grey): the mask is the one of that colour, and
            # differs from the mask of the colour read, so a main() that ignored --colour would fail here
            out = folder / "mask.png"
            code, _ = self.run_main(folder / "legwear.png", folder / "bare.png", out, "--colour", "0,0,0")
            self.assertEqual(code, 0)
            back = tights.read_rgb(out)
            given = tights.mask(legwear, bare, np.zeros(3))
            read = tights.mask(legwear, bare, tights.legwear_colour(legwear, bare))
            self.assertLess(np.abs(back[..., :2] - given[..., :2]).max(), 1.0 / 255.0)
            self.assertGreater(np.abs(back[..., :2] - read[..., :2]).max(), 4.0 / 255.0)

    def test_bad_colour(self):
        for text in ("59,59", "59,59,300", "a,b,c"):
            with self.assertRaises(ValueError):
                tights.parse_colour(text)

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
            code, said = self.run_main(missing, missing, out)
            self.assertEqual(code, 1)
            self.assertEqual(len(said.splitlines()), 1)
            self.assertTrue(said.startswith("tights: "))
            self.assertIn("missing.png", said)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
