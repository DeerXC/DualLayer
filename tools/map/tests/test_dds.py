"""Tests of the town's occlusion map as a BC4 file (tools/map/town/dds.py), from the project root:  python -m unittest discover -s tools/map/tests

The file is read back here by the rule of the format: every texel within a fourteenth of its block's range, the mips down to 1 x 1, the size that
src/render/ArtMap.h asks for.
"""
import os
import struct
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from town import dds  # noqa: E402


def unpacked(data, h, w):
    """The rows of one level from its blocks, as the GPU spreads them, not rounded."""
    out = np.empty((max(h, 4), max(w, 4)))
    at = 0
    for y in range(0, len(out), 4):
        for x in range(0, out.shape[1], 4):
            word, = struct.unpack_from("<Q", data, at)
            hi, lo = word & 255, word >> 8 & 255
            tones = [hi, lo] + [((7 - k) * hi + k * lo) / 7 for k in range(1, 7)]
            out[y:y + 4, x:x + 4] = np.reshape([tones[word >> 16 + 3 * i & 7] for i in range(16)], (4, 4))
            at += 8
    return out[:h, :w]


class Dds(unittest.TestCase):
    def test_a_map_reads_back(self):
        rng = np.random.default_rng(3)
        grey = rng.integers(0, 256, (16, 32), np.uint8)
        grey[:4, :4], grey[4:8, :4], grey[8:12, :4] = 255, 0, rng.integers(120, 123, (4, 4))      # flat blocks, and one of three near values
        data = dds.file_of(grey)
        self.assertEqual(data[:4] + data[84:88], b"DDS BC4U")
        self.assertEqual(struct.unpack_from("<I", data, 4) + struct.unpack_from("<2I", data, 12) + struct.unpack_from("<I", data, 28), (124, 16, 32, 6))
        at, level = 128, grey                                    # after "DDS " and the header
        while True:
            h, w = level.shape
            size = -(-h // 4) * -(-w // 4) * 8
            read = unpacked(data[at:at + size], h, w)
            for y in range(0, h, 4):
                for x in range(0, w, 4):
                    block = level[y:y + 4, x:x + 4].astype(float)
                    self.assertLessEqual(np.abs(read[y:y + 4, x:x + 4] - block).max(), np.ptp(block) / 14 + 1e-9)
            at += size
            if level.size == 1:
                break
            level = dds.halved(level)
        self.assertEqual(at, len(data))

    def test_a_mip_is_the_mean(self):
        self.assertEqual(dds.halved(np.array([[1, 2, 255, 255], [3, 4, 255, 255]], np.uint8)).tolist(), [[3, 255]])      # 2.5 is rounded up
        self.assertEqual(dds.halved(np.array([[10, 20]], np.uint8)).tolist(), [[15]])

    def test_other_sides_are_refused(self):
        for shape in ((2, 4), (12, 16), (0, 4)):
            with self.assertRaises(ValueError):
                dds.file_of(np.zeros(shape, np.uint8))


if __name__ == "__main__":
    unittest.main()
