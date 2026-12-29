"""dds.py - the town's occlusion map as the GPU reads it: a DDS file of one channel, compressed to BC4, with every mip down to 1 x 1. The game hands
the bytes to Direct3D as they are (src/render/ArtMap.h).

BC4 keeps a block of 4 x 4 texels in 8 bytes: its highest and its lowest value, then for each texel 3 bits that say which of the two or of the six
values spread evenly between them it takes. So it halves a map of bytes, and a texel is off by a fourteenth of its block's range at most. The GPU
cannot make the mips of a compressed texture, so each is made here, the mean of 2 x 2 texels of the one before, and compressed.
"""
import struct

import numpy as np

FLAGS = 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000      # caps, height, width, pixel format, mip count, linear size
CAPS = 0x8 | 0x1000 | 0x400000                  # complex, texture, mipmap


def blocks(grey):
    """The BC4 blocks of 8-bit rows (height, width), as bytes. A level smaller than a block repeats its last row and column."""
    h, w = grey.shape
    full = np.pad(grey, ((0, -h % 4), (0, -w % 4)), mode="edge")
    texels = full.reshape(full.shape[0] // 4, 4, full.shape[1] // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    hi, lo = texels.max(axis=1), texels.min(axis=1)
    span = (hi - lo).astype(np.int32)[:, None]
    step = ((texels - lo[:, None]).astype(np.int32) * 7 + span // 2) // np.maximum(span, 1)       # 0 the lowest .. 7 the highest, the nearest
    code = np.array([1, 7, 6, 5, 4, 3, 2, 0], np.uint64)[step]            # the GPU's order: 0 the highest, 1 the lowest, 2 .. 7 from the highest down
    code[span[:, 0] == 0] = 0
    word = hi.astype(np.uint64) | lo.astype(np.uint64) << np.uint64(8)
    for i in range(16):
        word |= code[:, i] << np.uint64(16 + 3 * i)
    return word.astype("<u8").tobytes()


def halved(grey):
    """The next mip: the mean of each 2 x 2 texels; a side of 1 stays."""
    h, w = grey.shape
    wide = np.pad(grey, ((0, h % 2), (0, w % 2)), mode="edge").astype(np.uint16)
    return ((wide[0::2, 0::2] + wide[0::2, 1::2] + wide[1::2, 0::2] + wide[1::2, 1::2] + 2) // 4).astype(np.uint8)


def two_of(first, second):
    """The BC5 file of two BC4 files of one size: a block of BC5 is a block of BC4 for each channel."""
    pair = np.stack([np.frombuffer(f[128:], "<u8") for f in (first, second)], axis=1)
    head = bytearray(first[:128])
    head[84:88] = b"BC5U"
    head[20:24] = struct.pack("<I", 2 * struct.unpack_from("<I", first, 20)[0])       # the bytes of the largest level
    return bytes(head) + pair.tobytes()


def file_of(grey):
    """The file of 8-bit rows (height, width), or of two channels (height, width, 2), whose sides are powers of two of at least 4, as bytes."""
    grey = np.asarray(grey, np.uint8)
    if grey.ndim == 3:                         # BC5: the blocks of the first channel and of the second in turn
        return two_of(file_of(grey[..., 0]), file_of(grey[..., 1]))
    h, w = grey.shape
    if min(h, w) < 4 or h & (h - 1) or w & (w - 1):
        raise ValueError("a map of %d x %d texels: the sides are powers of two of at least 4" % (w, h))
    levels = [blocks(grey)]
    while grey.size > 1:
        grey = halved(grey)
        levels.append(blocks(grey))
    form = struct.pack("<2I4s5I", 32, 0x4, b"BC4U", 0, 0, 0, 0, 0)        # the pixel format: named by its four letters
    head = struct.pack("<7I44x", 124, FLAGS, h, w, len(levels[0]), 0, len(levels)) + form + struct.pack("<5I", CAPS, 0, 0, 0, 0)
    return b"DDS " + head + b"".join(levels)
