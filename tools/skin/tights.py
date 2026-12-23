"""The tights' mask of a VRoid body (docs/DESIGN.md 6.7), from two exports of the same body texture.

    python tools/skin/tights.py LEGWEAR.png BARE.png OUT.png [--colour R,G,B]

LEGWEAR is the body texture with VRoid's legwear painted in as it is, in one flat colour C, BARE the same texture
with the legwear hidden. Where the legwear is, VRoid lays C over the skin by its opacity a, so
legwear = bare + a * (C - bare) in each channel and a = (legwear - bare) / (C - bare). C is --colour (0 .. 255 a
channel), or else the most common colour of LEGWEAR among the pixels where it differs from BARE (by more than
DIFFERS_BY). The three channels give one a by least squares: the channel where C is furthest from the skin counts
most, and a skin so close to C that no channel has room (the room's squares sum to under NO_ROOM) leaves a unknown
(0). Legwear painted pure white is C = 1, the same rule.

The mask, an RGB PNG of the textures' size:
  R  where the tights are at all: a from 0 at WHERE_FROM (the noise of 8-bit colour) to 1 at WHERE_FULL (smoothstep),
     so the faint fringe of an anti-aliased edge keeps a part; how thick they are is G's
  G  their thinning by stretch: how much thinner than their thickest they are there, 1 - a / a_full, a_full being the
     THICKEST_PERCENTILE of a where they are at all; 0 where VRoid painted them even, however sheer. Painted further
     by hand (the knees, the front of the thighs)
  B  0; the cooker puts the neck there (faceshade.py neck)
cook.py --tights puts it on the body's material; the game's character shader draws the tights by it.

Refused: textures of two sizes, a LEGWEAR that does not differ from BARE, or a pair that differs by more than the
legwear (LEGWEAR moved away from C by more than DIFFERS_BY in some channel in more than AWAY_SHARE of the pixels: two
exports of different models or layouts).
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image

WHERE_FROM = 0.02
WHERE_FULL = 0.25
THICKEST_PERCENTILE = 95.0
DIFFERS_BY = 8.0 / 255.0
AWAY_SHARE = 0.01
NO_ROOM = 1e-4  # the three channels' room toward C, squared and summed: under it, about 0.006 a channel, no telling


def legwear_colour(legwear, bare):
    """C (3, 0 .. 1): the most common 8-bit colour of `legwear` where it differs from `bare` (H x W x 3, 0 .. 1)."""
    differs = np.any(np.abs(legwear - bare) > DIFFERS_BY, axis=2)
    if not differs.any():
        raise ValueError("the legwear texture does not differ from the bare one: no legwear painted in")
    colours = np.round(legwear[differs] * 255.0).astype(np.int64)
    keys = (colours[:, 0] << 16) | (colours[:, 1] << 8) | colours[:, 2]  # one number a colour, to count them
    values, counts = np.unique(keys, return_counts=True)
    key = int(values[np.argmax(counts)])
    return np.array([key >> 16, (key >> 8) & 255, key & 255], dtype=np.float64) / 255.0


def opacity(legwear, bare, colour):
    """The legwear's opacity a (H x W, 0 .. 1) from two textures (H x W x 3, 0 .. 1) and its colour C (3):
    legwear = bare + a * (C - bare)."""
    room = colour - bare
    weight = np.sum(room * room, axis=2)
    a = np.sum((legwear - bare) * room, axis=2) / np.maximum(weight, 1e-6)
    a[weight < NO_ROOM] = 0.0  # a skin with no room toward C: no telling
    return np.clip(a, 0.0, 1.0)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mask(legwear, bare, colour):
    """The mask (H x W x 3, 0 .. 1) of the module comment, from two textures (H x W x 3, 0 .. 1) and the legwear's
    colour C (3, 0 .. 1)."""
    if legwear.shape != bare.shape:
        raise ValueError("the textures are of two sizes: %s and %s" % (legwear.shape[:2], bare.shape[:2]))
    change = legwear - bare
    away = np.any((change * (colour - bare) < 0.0) & (np.abs(change) > DIFFERS_BY), axis=2)
    if away.mean() > AWAY_SHARE:
        raise ValueError("%.1f%% of the legwear texture moved away from the legwear's colour: not two exports of one "
                         "body" % (100.0 * away.mean()))
    a = opacity(legwear, bare, colour)
    where = smoothstep(WHERE_FROM, WHERE_FULL, a)
    there = a[where > 0.0]
    thickest = float(np.percentile(there, THICKEST_PERCENTILE)) if there.size else 1.0
    thinning = np.clip(1.0 - a / max(thickest, 1e-3), 0.0, 1.0) * (where > 0.0)
    out = np.zeros(legwear.shape, dtype=np.float64)
    out[..., 0] = where
    out[..., 1] = thinning
    return out


def read_rgb(path):
    """The image at `path` as H x W x 3, 0 .. 1. Only 8-bit images: Pillow clips a 16-bit one to white instead
    of scaling it down; VRoid exports 8-bit PNGs."""
    with Image.open(path) as image:
        if image.mode not in ("RGB", "RGBA", "P", "L", "LA"):
            raise ValueError("%s is an image of mode %s; the tool reads 8-bit colour or grey" % (path, image.mode))
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def parse_colour(text):
    """C (3, 0 .. 1) from "R,G,B", each 0 .. 255."""
    parts = text.split(",")
    if len(parts) != 3 or not all(p.strip().isdigit() and int(p) <= 255 for p in parts):
        raise ValueError("--colour %s: three numbers 0 .. 255, as 59,59,59" % text)
    return np.array([int(p) for p in parts], dtype=np.float64) / 255.0


def write_rgb(image, path):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.round(np.clip(image, 0.0, 1.0) * 255.0).astype(np.uint8), "RGB").save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("legwear", help="the body texture with the legwear painted in as it is")
    parser.add_argument("bare", help="the same body texture with the legwear hidden")
    parser.add_argument("out", help="the mask to write (PNG)")
    parser.add_argument("--colour", help="the legwear's colour R,G,B (0 .. 255); read from LEGWEAR when not given")
    args = parser.parse_args()
    try:
        legwear, bare = read_rgb(args.legwear), read_rgb(args.bare)
        colour = parse_colour(args.colour) if args.colour else legwear_colour(legwear, bare)
        m = mask(legwear, bare, colour)
    except (OSError, ValueError) as e:  # OSError: missing, unreadable or not an image
        print("tights: %s" % e, file=sys.stderr)
        return 1
    write_rgb(m, args.out)
    c = np.round(colour * 255.0).astype(int)
    covered, thinned = 100.0 * float(np.mean(m[..., 0] > 0.5)), 100.0 * float(np.mean(m[..., 1] > 0.05))
    print("tights: %s, legwear colour %d,%d,%d, %.1f%% of the texture in tights, %.1f%% thinned"
          % (args.out, c[0], c[1], c[2], covered, thinned))
    return 0


if __name__ == "__main__":
    sys.exit(main())
