#!/usr/bin/env python3
"""test_textures.py - writes the two textures of the material test (`DualLayer.exe --material-test`, data/test/materials.ini).

Why:    the textures prove the colour path of the renderer (sRGB, mips, the wrap sampler, alpha cutout, two sides) with
        pictures whose every pixel is known, so a wrong path shows at once: a checker that repeats twice on each face of a
        cube (wrap; its squares grey out evenly into the distance if the mips average in linear light), with a red corner
        that shows which way up it is; and a leaf whose outside is clear (alpha 0), cut out by the shader.
Output: data/test/checker.png (64 x 64, opaque) and data/test/leaf.png (128 x 128, alpha 0 or 255), 8-bit RGBA PNG.
Use:    python tools/test_textures.py
Plain Python 3, standard library only (zlib writes the PNG).
"""
import math
import pathlib
import struct
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "test"


def write_png(path, width, height, pixels):
    """pixels: a list of rows, each a list of (r, g, b, a) tuples of 0 .. 255."""
    path.write_bytes(png_bytes(width, height, pixels))


def png_bytes(width, height, pixels):
    """The bytes of an 8-bit RGBA PNG (tools/skin/figure.py embeds them in a .glb)."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)  # filter 0 on every row

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)  # 8 bits, RGBA
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def checker():
    size, square = 64, 8
    light, dark, red = (226, 214, 190, 255), (58, 68, 92, 255), (200, 40, 30, 255)
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            if x < square and y < square:
                row.append(red)  # the top left square: the way up of the texture
            else:
                row.append(light if (x // square + y // square) % 2 == 0 else dark)
        rows.append(row)
    return size, rows


def leaf():
    size = 128
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            # the leaf along the diagonal from bottom left to top right: an ellipse in the turned frame
            u = ((x - 64) + (64 - y)) / math.sqrt(2.0) / 60.0  # along the leaf, -1 .. 1
            v = ((x - 64) - (64 - y)) / math.sqrt(2.0) / 26.0  # across it
            inside = u * u + v * v <= 1.0
            stem = abs(v) < 0.08 and -1.25 < u < -0.9
            if not (inside or stem):
                row.append((0, 0, 0, 0))
                continue
            vein = abs(v) < 0.06 or abs(abs(v) - 0.5 * (1.0 - abs(u * 2.0 % 1.0))) < 0.05
            shade = 0.75 + 0.25 * u
            green = (int(70 * shade), int(150 * shade), int(50 * shade))
            row.append((150, 190, 90, 255) if vein else green + (255,))
        rows.append(row)
    return size, rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in (("checker.png", checker), ("leaf.png", leaf)):
        size, rows = make()
        write_png(OUT / name, size, size, rows)
        print("test_textures: wrote %s (%d x %d)" % ((OUT / name).relative_to(ROOT), size, size))


if __name__ == "__main__":
    main()
