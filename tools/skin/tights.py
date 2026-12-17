"""The tights' mask of a VRoid body (docs/DESIGN.md 6.7), from two exports of the same body texture.

    python tools/skin/tights.py WHITE.png BARE.png OUT.png

WHITE is the body texture with the tights painted pure white, BARE the same texture without tights. Where the tights
are, VRoid lays their colour over the skin by their opacity a, so white = bare + a * (1 - bare) in each channel and
a = (white - bare) / (1 - bare). The three channels give one a by least squares: the channel with the most room to
whiten counts most, and a skin so pale that no channel has room (the room's squares sum to under NO_ROOM) leaves a
unknown (0).

The mask, an RGB PNG of the textures' size:
  R  where the tights are at all: a from 0 at WHERE_FROM (the noise of 8-bit colour) to 1 at WHERE_FULL (smoothstep),
     so the faint fringe of an anti-aliased edge keeps a part; how thick they are is G's
  G  their thinning by stretch: how much thinner than their thickest they are there, 1 - a / a_full, a_full being the
     THICKEST_PERCENTILE of a where they are at all; 0 where VRoid painted them even, however sheer. Painted further
     by hand (the knees, the front of the thighs)
  B  0
cook.py --tights puts it on the body's material; the game's character shader draws the tights by it.

Refused: textures of two sizes, or a pair that differs by more than tights (WHITE darker than BARE in more than
DARKER_SHARE of the pixels: two exports of different models or layouts).
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image

WHERE_FROM = 0.02
WHERE_FULL = 0.25
THICKEST_PERCENTILE = 95.0
DARKER_BY = 8.0 / 255.0
DARKER_SHARE = 0.01
NO_ROOM = 1e-4  # the three channels' room to whiten, squared and summed: under it, about 0.006 a channel, no telling


def opacity(white, bare):
    """The tights' opacity a (H x W, 0 .. 1) from two textures (H x W x 3, 0 .. 1): white = bare + a * (1 - bare)."""
    room = 1.0 - bare
    weight = np.sum(room * room, axis=2)
    a = np.sum((white - bare) * room, axis=2) / np.maximum(weight, 1e-6)
    a[weight < NO_ROOM] = 0.0  # a skin with no room to whiten: no telling
    return np.clip(a, 0.0, 1.0)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mask(white, bare):
    """The mask (H x W x 3, 0 .. 1) of the module comment, from two textures (H x W x 3, 0 .. 1)."""
    if white.shape != bare.shape:
        raise ValueError("the textures are of two sizes: %s and %s" % (white.shape[:2], bare.shape[:2]))
    darker = np.any(white < bare - DARKER_BY, axis=2)
    if darker.mean() > DARKER_SHARE:
        raise ValueError("%.1f%% of the white texture is darker than the bare one: not two exports of one body"
                         % (100.0 * darker.mean()))
    a = opacity(white, bare)
    where = smoothstep(WHERE_FROM, WHERE_FULL, a)
    there = a[where > 0.0]
    thickest = float(np.percentile(there, THICKEST_PERCENTILE)) if there.size else 1.0
    thinning = np.clip(1.0 - a / max(thickest, 1e-3), 0.0, 1.0) * (where > 0.0)
    out = np.zeros(white.shape, dtype=np.float64)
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


def write_rgb(image, path):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.round(np.clip(image, 0.0, 1.0) * 255.0).astype(np.uint8), "RGB").save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("white", help="the body texture with the tights painted pure white")
    parser.add_argument("bare", help="the same body texture without tights")
    parser.add_argument("out", help="the mask to write (PNG)")
    args = parser.parse_args()
    try:
        m = mask(read_rgb(args.white), read_rgb(args.bare))
    except (OSError, ValueError) as e:  # OSError: missing, unreadable or not an image
        print("tights: %s" % e, file=sys.stderr)
        return 1
    write_rgb(m, args.out)
    print("tights: %s, %.1f%% of the texture in tights, %.1f%% thinned" %
          (args.out, 100.0 * float(np.mean(m[..., 0] > 0.5)), 100.0 * float(np.mean(m[..., 1] > 0.05))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
