"""What the clearance leaves of the island's rock (art/rock/field.py waste, shreds; docs/DESIGN.md 7.13)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "art" / "rock"))
from common import CELL  # noqa: E402
from field import shreds, waste  # noqa: E402

N = 80                                                          # cells a side: 4 m, the ground in the lowest metre


def field(*boxes):
    """(G, ground): boxes of stone (from, to, in metres) over flat ground."""
    G, ground = np.full((N, N, N), 1.0, np.float32), np.zeros((N, N, N), bool)
    ground[:, :, :20] = True
    for lo, hi in boxes:
        G[tuple(slice(round(a / CELL), round(b / CELL)) for a, b in zip(lo, hi))] = -1.0
    return G, ground


class LeftOfTheRockTest(unittest.TestCase):
    def left(self, box):
        """The share of a box that stays, of what of it is over the ground."""
        G, ground = field(box)
        stone = (G < 0) & ~ground
        return ((waste(G, ground) < 0) & stone).sum() / stone.sum()

    def test_a_block_stays_and_a_post_and_a_fin_go(self):
        self.assertGreater(self.left(((1, 1, 0.5), (3, 3, 3))), 0.98)
        self.assertLess(self.left(((1.8, 1.8, 0.5), (2.15, 2.15, 3))), 0.15)
        self.assertLess(self.left(((1, 1.8, 0.5), (3, 2.1, 3))), 0.15)

    def test_a_piece_that_hangs_on_nothing_goes(self):
        self.assertEqual(self.left(((1, 1, 2), (2.5, 2.5, 3.5))), 0.0)

    def test_a_thin_cover_stays_and_a_patch_alone_goes(self):
        G, ground = field(((1, 1, 0.5), (3, 3, 1.15)))
        self.assertTrue((waste(G, ground)[(G < 0) & ~ground] < 0).all())
        self.assertTrue(shreds(G, ground)[(G < 0) & ~ground].all())
        joined, ground = field(((1, 1, 0.5), (3, 3, 1.15)), ((1, 1, 0.5), (2, 2, 2)))
        self.assertFalse(shreds(joined, ground).any())


if __name__ == "__main__":
    unittest.main()
