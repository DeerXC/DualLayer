"""leaves.py - draws the leaf picture of the plants, data/plants/leaves.png (DESIGN 6.13): 512 x 512, a square of 256 for each kind of leaf. The picture may be
painted over or replaced by hand: the game asks only for the four squares (look.py TILES) and an alpha that says where a leaf is.

    python art/plants/leaves.py

A square holds one spray of leaves as it lies on a card. The colour is a value only, near white: the plant's own colour multiplies it (land.PLANTS tints), so one picture
serves every tint. Alpha is cut at one half in the game (shaders/plants.hlsli) and its mips are made so that a far card keeps its leaves (render/Plants.h).
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SIDE, OVER = 256, 4                       # UNITS: pixels of a square; drawn this many times larger and reduced, so the edges are smooth
OUT = Path(__file__).resolve().parents[2] / "data" / "plants" / "leaves.png"
# for each square, in reading order: how many leaves, their length and width (parts of the square), how far from the middle they start, the
# turn of the spray (degrees either side of up; 180: all round) and the points of the leaf's outline (0: round, 1: a needle)
SPRAYS = dict(pine=dict(n=120, long=0.17, wide=0.045, reach=0.33, turn=180.0, point=0.6),
              olive=dict(n=84, long=0.17, wide=0.062, reach=0.32, turn=180.0, point=0.5),
              cypress=dict(n=90, long=0.19, wide=0.060, reach=0.34, turn=30.0, point=0.6),
              shrub=dict(n=56, long=0.17, wide=0.115, reach=0.31, turn=180.0, point=0.2))
VALUES = (0.80, 0.90, 1.0)                # the flat values of the leaves, the lower ones drawn first: a painter's two or three greens


def leaf(draw, x, y, angle, long, wide, point, value):
    """One leaf from (x, y) along `angle` (radians, up is -y): a lens whose widest place moves to its middle as `point` grows."""
    left, right = [], []
    for k in range(13):
        s = k / 12.0
        half = 0.5 * wide * (math.sin(math.pi * s) ** (0.6 + point))
        cx, cy = x + math.sin(angle) * long * s, y - math.cos(angle) * long * s
        nx, ny = math.cos(angle) * half, math.sin(angle) * half
        left.append((cx + nx, cy + ny)); right.append((cx - nx, cy - ny))
    v = int(round(255 * value))
    draw.polygon(left + right[::-1], fill=(v, v, v, 255))


def spray(kind, numbers):
    rng = np.random.default_rng(sum(map(ord, kind)))
    side = SIDE * OVER
    ground = int(round(255 * float(np.mean(VALUES))))                      # the value under the clear part: the mips mix it in at an edge
    image = Image.new("RGBA", (side, side), (ground, ground, ground, 0))
    draw = ImageDraw.Draw(image)
    turn = math.radians(numbers["turn"])
    for k in range(numbers["n"]):
        # the spray is filled evenly (the golden angle, the root of the share), the outer leaves first
        share = 1.0 - (k + 0.5) / numbers["n"]
        around = k * math.pi * (3.0 - math.sqrt(5.0)) + rng.uniform(-0.2, 0.2)
        r = numbers["reach"] * math.sqrt(share)
        x, y = 0.5 + r * math.sin(around), 0.5 - r * math.cos(around)
        aim = around if turn >= math.pi else rng.uniform(-turn, turn)
        aim += rng.uniform(-0.9, 0.9)
        if turn < math.pi:
            y += 0.08
        size = rng.uniform(0.8, 1.05)
        leaf(draw, x * side, y * side, aim, numbers["long"] * size * side, numbers["wide"] * size * side, numbers["point"], VALUES[min(int(3 * k / numbers["n"] + rng.uniform(-0.4, 0.4)), 2)])
    return image.resize((SIDE, SIDE), Image.LANCZOS)


def main():
    page = Image.new("RGBA", (2 * SIDE, 2 * SIDE))
    for k, (kind, numbers) in enumerate(SPRAYS.items()):
        square = spray(kind, numbers)
        page.paste(square, (SIDE * (k % 2), SIDE * (k // 2)))
        print("leaves: %-8s %.0f%% of its square covered" % (kind, 100 * (np.asarray(square)[..., 3] >= 128).mean()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    page.save(OUT, optimize=True)


if __name__ == "__main__":
    main()
