"""png.py - greyscale 8-bit PNG, written and read with NumPy and zlib only: the occlusion maps of the hand-made art (tools/art/export.py writes one for
each piece, town/art.py packs them into the town's one map). It has no import of its own package, so Blender's Python loads it by its folder.

Each row is filtered as its difference from the row above (PNG filter 2, "Up"): the smooth shading of an occlusion map is then near zero and deflates
small. The reader takes what the writer writes (filters 0 and 2, one IDAT or several); anything else is refused.
"""
import struct
import zlib

import numpy as np

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def write_grey(path, rows):
    """Writes 8-bit rows (height, width) as a greyscale PNG."""
    rows = np.asarray(rows, np.uint8)
    up = np.diff(rows, axis=0, prepend=np.zeros((1, rows.shape[1]), np.uint8))           # wraps modulo 256, as the filter does
    raw = np.hstack([np.full((len(rows), 1), 2, np.uint8), up]).tobytes()

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", rows.shape[1], rows.shape[0], 8, 0, 0, 0, 0)        # width, height, 8 bits, greyscale, deflate, no interlace
    with open(path, "wb") as f:
        f.write(SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def read_grey(path):
    """The rows (height, width) of an 8-bit greyscale PNG with rows filtered None or Up; ValueError for any other."""
    with open(path, "rb") as f:
        data = f.read()
    if not data.startswith(SIGNATURE):
        raise ValueError("%s is not a PNG" % path)
    at, idat, size = len(SIGNATURE), b"", None
    while at < len(data):
        n, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + n]
        if kind == b"IHDR":
            w, h, depth, colour, _c, _f, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or colour != 0 or interlace != 0:
                raise ValueError("%s is not an 8-bit grey PNG" % path)
            size = (h, w)
        elif kind == b"IDAT":
            idat += body
        at += 12 + n
    if size is None:
        raise ValueError("%s has no header" % path)
    h, w = size
    raw = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, w + 1)
    filters, rows = raw[:, 0], raw[:, 1:]
    if not np.isin(filters, (0, 2)).all():
        raise ValueError("%s uses a filter other than None and Up" % path)
    out = np.empty((h, w), np.uint8)
    prev = np.zeros(w, np.uint8)
    for y in range(h):
        prev = rows[y] + prev if filters[y] == 2 else rows[y].copy()                       # uint8: the sum wraps modulo 256, as the filter does
        out[y] = prev
    return out
