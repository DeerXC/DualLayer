"""photos.py - the fixed pictures of the photos (docs/DESIGN.md 3.13): the Release exe draws each placed spot of data/photos.tsv in the photo's moment,
from the eye of a body on the spot, and the square of the finder is cut out of it and given the look of an instant photo.

    python tools/photos.py            # every placed photo into data/photos/ID.png
    python tools/photos.py N1 E2      # these

A photo lines up with the world in the viewfinder because it is the same cut of the same lens: --from-eye draws through the finder's lens
(src/scene/Viewfinder.h kFinderFovDeg), and SHARE is the finder's side. Draw them again after a change of the island or of a moment's light that is
seen from a spot. The words on the back are not in the picture.
KEEP IN SYNC: SHARE with src/render/ViewfinderPass.h kFinderShare; look() with shaders/photo.hlsli InstantPhoto.
"""
import argparse
import configparser
import math
import sys

import numpy as np
from PIL import Image

import shots

SHARE = 0.78     # the side of the square, a part of the screen's height
SIZE = 512       # UNITS: pixels, the side of a photo (src/render/PhotoTargets.h kSize)
WINDOW = "1600x900"
OUT = shots.ROOT / "data" / "photos"


def spots():
    """{id: (moment, [x, y, z, yaw, pitch])} of the placed photos, in the units of --start (metres, radians)."""
    found = {}
    for line in (shots.ROOT / "data" / "photos.tsv").read_text(encoding="utf-8").splitlines():
        cells = line.split("\t")
        if line.startswith("#") or len(cells) < 4 or cells[0] == "photo" or cells[2] == "?" or cells[3] == "?":
            continue
        yaw, pitch = (math.radians(float(v)) for v in cells[3].split())
        found[cells[0]] = (cells[1], [float(v) for v in cells[2].split()] + [yaw, pitch])
    return found


def look(rgb, numbers):
    """InstantPhoto of shaders/photo.hlsli on a linear picture (rows, columns, 3)."""
    rows, columns, _ = rgb.shape
    y = rgb @ np.array([0.2126, 0.7152, 0.0722])
    p = y[..., None] + (rgb - y[..., None]) * numbers["saturation"]
    light = (y * y * (3.0 - 2.0 * y))[..., None]
    warm = np.array([1.0 + numbers["warmth"], 1.0, 1.0 - numbers["warmth"]])
    cool = np.array([1.0 - numbers["warmth"], 1.0, 1.0 + numbers["warmth"]])
    p = p * (cool + (warm - cool) * light)
    dv = ((np.arange(rows) + 0.5) / rows - 0.5)[:, None]
    du = ((np.arange(columns) + 0.5) / columns - 0.5)[None, :]
    p = p * (1.0 - numbers["vignette"] * 2.0 * (du * du + dv * dv))[..., None]
    return np.clip(numbers["lift"] + p * (1.0 - numbers["lift"]), 0.0, 1.0)


def develop(shot, out, numbers):
    """The photo of the picture `shot`: the square of the finder, SIZE pixels, with the look of the print."""
    picture = Image.open(shot).convert("RGB")
    side = SHARE * picture.height
    left, top = (picture.width - side) / 2, (picture.height - side) / 2
    square = picture.resize((SIZE, SIZE), Image.LANCZOS, box=(left, top, left + side, top + side))
    c = np.asarray(square, dtype=np.float64) / 255.0
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    p = look(linear, numbers)
    srgb = np.where(p <= 0.0031308, p * 12.92, 1.055 * p ** (1 / 2.4) - 0.055)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.round(srgb * 255.0).astype(np.uint8)).save(out, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("photos", nargs="*", help="the photos to draw; none: every placed one")
    args = parser.parse_args()
    placed = spots()
    wanted = args.photos or list(placed)
    for name in wanted:
        if name not in placed:
            raise SystemExit("photos: %s has no spot in data/photos.tsv yet" % name)
    config = configparser.ConfigParser(inline_comment_prefixes="#", strict=False)
    config.read(shots.ROOT / "config" / "default.ini", encoding="utf-8")
    numbers = {k: config.getfloat("photo", k) for k in ("lift", "saturation", "warmth", "vignette")}

    work = shots.ROOT / "build" / "art" / "photos"
    work.mkdir(parents=True, exist_ok=True)
    jobs = [(work / (name + ".png"), placed[name][0], placed[name][1]) for name in wanted]
    missing = shots.game_shots(jobs, work / "shots.txt", WINDOW, ["--from-eye"])
    if missing:
        raise SystemExit("photos: not drawn (logs/dual.log says why): %s" % ", ".join(p.stem for p in missing))
    for name, (shot, _, _) in zip(wanted, jobs):
        develop(shot, OUT / (name + ".png"), numbers)
        print("photos: data/photos/%s.png" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
