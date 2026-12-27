"""painted.py - what is painted on a figure of person.py by where it lies: prints of cloth, a collar, freckles, a beard, lines of age.

VRoid lays skin and cloth out in pictures of its own, so a pattern drawn there is bent and stretched on the figure. Each texel is asked
for its place on the figure instead and which way the cloth faces there, and gets its colour by that. A mark is a function
(place (n, 3), normal (n, 3)) -> colour (n, 3), share (n,), laid over the picture of one cloth. Lengths on the face are shares of its
height, on the body metres.
"""
import io

import numpy as np
from PIL import Image

import cast
import cook
import dress
import kin
from features import middle, smooth

FACE = "Face_00_SKIN"


class Features:
    """Where the features of a face are, after features.py."""

    def __init__(self, cooked):
        def of(name):
            return cooked["positions"][kin.points(cooked, name)].astype(float)
        skin, eyes, mouth = of(FACE), of("EyeWhite"), of("FaceMouth")
        self.high = np.ptp(skin[:, 1])
        left = eyes[eyes[:, 0] > 0]
        self.eye, self.half = middle(left), np.ptp(left, axis=0) / 2
        self.mouth = np.median(mouth[mouth[:, 2] > np.percentile(mouth[:, 2], 80)][:, 1])


def flat(n, colour):
    return np.ones((n, 3)) * dress.rgb(colour)


def packed(picture):
    out = io.BytesIO()
    Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8)).save(out, "PNG")
    return out.getvalue(), "png"


def paint(cooked, images, cloth, mark):
    """Lays `mark` over the picture of `cloth`, which becomes its picture in the shade as well."""
    index = cooked["materials"][cast.triangles(cooked, cloth)[1][0]]["image"]
    row, column, place, _ = cast.on_surface(cooked, images, cloth, cooked["positions"].astype(float))
    normal = cast.on_surface(cooked, images, cloth, cooked["normals"].astype(float))[2]
    old = cast.picture(images, index).astype(float)
    colour, share = mark(place, normal)
    new = old[..., :3].copy()
    new[row, column] += (colour - new[row, column]) * np.asarray(share, float)[:, None]
    images[index] = packed(np.dstack((np.clip(cast.past_seams(cooked, cloth, new, 4), 0, 255), old[..., 3])))
    for m in cooked["materials"]:
        if m["image"] == index:
            m["toon"]["shade_image"] = index


# ---- cloth

def plan(place, normal, size):
    """The plan of a print: seen from the front, the side or above, by the way the cloth faces. Wound round the body it would be drawn
    out on the shoulders, which are nearly level."""
    way = (np.abs(normal) * (1.0, 1.0, 1.4)).argmax(1)
    across = np.where(way == 0, place[:, 2], place[:, 0])
    along = np.where(way == 1, place[:, 2], place[:, 1])
    return across / size, along / size


def cells(place, normal, size):
    """The cells of a print, every other row half a cell on: the number of each and the place in it, from its middle."""
    u, v = plan(place, normal, size)
    u = u + 0.5 * (np.floor(v) % 2)
    i, j = np.floor(u), np.floor(v)
    return i, j, u - i - 0.5, v - j - 0.5


def crosses(cooked, images, on, size, colour):
    """Kasuri: small woven crosses."""
    def mark(place, normal):
        _, _, a, b = cells(place, normal, size)
        a, b = np.abs(a), np.abs(b)
        return flat(len(place), colour), 0.85 * (((a < 0.20) & (b < 0.055)) | ((b < 0.20) & (a < 0.055)))
    paint(cooked, images, on, mark)


def flowers(cooked, images, on, size, colours, heart, radius=0.27, petals=5):
    """Flowers strewn over a cloth, each a little off its cell and of its own size, turn and colour."""
    def mark(place, normal):
        i, j, a, b = cells(place, normal, size)
        chance = np.sin(i * 12.9898 + j * 78.233) * 43758.5453      # a number of each cell, 0 .. 1
        chance = chance - np.floor(chance)
        second = (chance * 17.3) % 1
        a, b = a - 0.18 * (chance - 0.5), b - 0.22 * (second - 0.5)
        off, turn = np.hypot(a, b), np.arctan2(b, a) + chance * 6
        edge = radius * (0.8 + 0.4 * second) * (1 + 0.22 * np.cos(petals * turn))
        colour = np.array([dress.rgb(c) for c in colours])[(chance * len(colours)).astype(int) % len(colours)]
        colour = np.where((off < edge * 0.30)[:, None], dress.rgb(heart), colour)
        return colour, 0.95 * np.clip((edge - off) * size * 600 + 0.5, 0, 1)
    for cloth in on:
        paint(cooked, images, cloth, mark)


def stripes(cooked, images, on, size, colour, sleeve, arms):
    """Hoops round the body, and round the arms: beyond `sleeve` metres from the middle and over `arms`, a share of the figure's height."""
    high = cooked["positions"][:, 1].max()

    def mark(place, _):
        out, up = np.abs(place[:, 0]), place[:, 1]
        t = np.where((out > sleeve) & (up > arms * high), out - sleeve + up.max(), up) / size
        return flat(len(place), colour), 0.9 * np.clip((0.17 - np.abs(t - np.floor(t) - 0.5)) * 60 + 0.5, 0, 1)
    paint(cooked, images, on, mark)


def collar(cooked, images, on, width, colour, seam, above=0.5, sash=None):
    """The band along the neck of a wrapped garment. VRoid cuts the neck out of the cloth's picture, so the band is what lies within
    `width` of a hole; holes under `above` (a share of the figure's height) are others, as those under the arms of a yukata. With `sash`, the
    height it is tied at (the same share), the band goes on down across the breast to it, the wearer's left side over the right."""
    high = cooked["positions"][:, 1].max()
    row, column, place, _ = cast.on_surface(cooked, images, on, cooked["positions"].astype(float))
    index = cooked["materials"][cast.triangles(cooked, on)[1][0]]["image"]
    hole = place[cast.picture(images, index)[row, column, 3] < 127]
    hole = hole[(np.abs(hole[:, 0]) < 0.075 * high) & (hole[:, 1] > above * high)]
    front = hole[hole[:, 2] > 0]
    foot = front[front[:, 1].argmin(), :2]                          # where the two sides cross
    left = np.sign(cook.bind_globals(cooked["joints"])[dress.number(cooked)["leftUpperArm"]][3][0])
    from scipy.spatial import cKDTree
    edge = cKDTree(hole[::3])

    def mark(place, _):
        off = edge.query(place)[0]
        band, line = off < width, np.abs(off - width) < 0.0016
        if sash is not None:
            way = np.array([-left * 0.060 * high, sash * high]) - foot
            way /= np.linalg.norm(way)
            from_foot = place[:, :2] - foot
            aside = np.abs(from_foot @ (way[1], -way[0]))
            below = (place[:, 2] > 0) & (from_foot @ way > 0) & (place[:, 1] > sash * high - 0.02)
            strip = below & (aside < width / 2)
            line = (line & ~strip) | (below & (np.abs(aside - width / 2) < 0.0016))
            band |= strip
        return np.where(line[:, None], dress.rgb(seam), dress.rgb(colour)), band | line
    paint(cooked, images, on, mark)


# ---- the face

def blush(cooked, images, colour, share):
    f = Features(cooked)

    def mark(place, _):
        x, y = np.abs(place[:, 0]) - 1.15 * f.eye[0], place[:, 1] - f.eye[1] + 0.17 * f.high
        return flat(len(place), colour), share * np.exp(-(x / (0.09 * f.high)) ** 2 - (y / (0.055 * f.high)) ** 2) * (place[:, 2] > 0)
    paint(cooked, images, FACE, mark)


def freckles(cooked, images, colour, share):
    """Ten on each cheek and nine over the nose, no two of one size."""
    f, dice = Features(cooked), np.random.default_rng(4)
    high, spots = f.high, []
    for side in (-1, 1):
        for _ in range(10):
            spots.append((side * (0.80 * f.eye[0] + dice.uniform(-0.09, 0.09) * high),
                          f.eye[1] - 0.165 * high + dice.uniform(-0.035, 0.035) * high, dice.uniform(0.0032, 0.0055) * high))
    for _ in range(9):
        spots.append((dice.uniform(-0.09, 0.09) * high, f.eye[1] - 0.135 * high + dice.uniform(-0.03, 0.03) * high,
                      dice.uniform(0.003, 0.005) * high))

    def mark(place, _):
        x, y, z = place.T
        on = np.max([np.clip((r - np.hypot(x - a, y - b)) / (0.003 * high) + 0.5, 0, 1) for a, b, r in spots], 0)
        return flat(len(place), colour), share * on * (z > 0)
    paint(cooked, images, FACE, mark)


def plaster(cooked, images, colour, pad, edge):
    """A sticking plaster over the nose."""
    f = Features(cooked)
    half, tall, at = 0.120 * f.high, 0.036 * f.high, f.eye[1] - 0.13 * f.high

    def mark(place, _):
        x, y = np.abs(place[:, 0]), np.abs(place[:, 1] - at - 0.18 * place[:, 0])
        colours = np.where((x < 0.35 * half)[:, None], dress.rgb(pad), dress.rgb(colour))
        colours = np.where(((x > 0.93 * half) | (y > 0.85 * tall))[:, None], dress.rgb(edge), colours)
        return colours, (x < half) & (y < tall) & (place[:, 2] > 0)
    paint(cooked, images, FACE, mark)


def beard(cooked, images, colour, share):
    """Short and full: from the sideburns down and over the lip as well, ending in single hairs; the mouth is left bare."""
    f = Features(cooked)
    high, mouth = f.high, f.mouth

    def mark(place, _):
        x, y, z = np.abs(place[:, 0]), place[:, 1], place[:, 2]
        round_ = np.arctan2(place[:, 0], z + 0.02)
        grain = 0.5 * np.sin(round_ * 61 + y * 310) + 0.5 * np.sin(round_ * 97 - y * 230 + 1)
        edge = mouth - 0.040 * high + (x / (0.36 * high)) ** 2 * 0.20 * high + np.clip(0.02 * high - z, 0, None) * 2.2   # up before the ear
        hairs = np.mean([np.sin(round_ * turn + y * lean) for turn, lean in ((71, 40), (127, -90), (211, 60), (337, -150))], 0)
        edge = edge - 0.014 * high + 0.012 * high * hairs         # it ends in hairs, at no two places alike
        cheeks = smooth((edge - y) / (0.038 * high) + 0.45)
        over = mouth + 0.062 * high - x * x / high
        lip = smooth((over - y) / (0.022 * high) + 0.5) * smooth((0.228 * high + 0.008 * high * hairs - x) / (0.022 * high))
        lip = lip * (y > mouth - 0.06 * high)
        bare = smooth((1 - np.hypot(x / (0.105 * high), (y - mouth + 0.028 * high) / (0.020 * high))) * 2.0 + 0.5)
        ear = np.where(y > mouth + 0.04 * high, smooth((z + 0.115 * high) / (0.04 * high)), 1)
        return flat(len(place), colour) * (1 + 0.10 * grain[:, None]), np.maximum(cheeks, lip) * (1 - bare) * share * ear * (z > -0.05)
    paint(cooked, images, FACE, mark)


def line_of(width, xs, ys):
    """A fold as cast.paint takes it: its width, then x and y by turns."""
    return [width] + [v for pair in zip(xs, ys) for v in pair]


def age(cooked, images, years, colour):
    """Lines by the places of the features: `years` 0 .. 1. Under the eyes first; from 0.3 down from the nose; from 0.45 at the corners of the
    eyes and on the brow."""
    f = Features(cooked)
    high, (ex, ey), (hx, hy), folds = f.high, f.eye[:2], f.half[:2], []
    for side in (-1, 1):
        t = np.linspace(-1, 1, 7)
        if years < 0.3:
            folds.append(line_of(0.0010, side * (ex + 0.6 * hx * t), ey - 1.4 * hy - 0.010 * high * (1 - t * t)))
            continue
        s = np.linspace(0, 1, 7)
        folds.append(line_of(0.0011 + 0.0016 * years, side * (0.115 * high + high * (0.045 * s + 0.02 * np.sin(3 * s))),
                             f.mouth + 0.33 * (ey - f.mouth) + high * (0.03 - 0.135 * s)))
        folds.append(line_of(0.0008 + 0.001 * years, side * (ex + 0.75 * hx * t), ey - 1.35 * hy - 0.012 * high * (1 - t * t)))
        if years > 0.45:
            s = np.linspace(0, 1, 4)
            for d in (0, -0.03, 0.03):
                folds.append(line_of(0.0008 + 0.0007 * years, side * (ex + 1.18 * hx + 0.05 * high * s),
                                     ey + 0.1 * hy + d * high * (1 + s) - 0.012 * high * s))
    if years > 0.45:
        t = np.linspace(-1, 1, 9)
        for up in (0.17,) if years < 0.7 else (0.155, 0.195, 0.235):
            folds.append(line_of(0.0009 + 0.0006 * years, 0.13 * high * t, ey + hy + high * (up - 0.012 * t * t)))
    cast.paint(cooked, images, [dict(on=FACE, side="front", colour=colour, folds=folds)])


def iris(cooked, images, top, bottom, light=0.13, pupil=0.24):
    """The irises anew: dark under the lid, their colour at the foot, a pupil and one catchlight, in the same place in both eyes."""
    m = next(m for m in cooked["materials"] if "EyeIris" in m["name"])
    old = cast.picture(images, m["image"])
    high, wide = old.shape[:2]
    row, column = np.mgrid[0:high, 0:wide] + 0.5
    out, there = old.astype(float), old[..., 3] > 127

    def step(t, sharp):
        return np.clip(t * sharp + 0.5, 0, 1)[..., None]
    for left in (0, wide // 2):                                     # an eye in each half of the picture
        y, x = np.nonzero(there[:, left:left + wide // 2])
        if not len(x):
            continue
        u = (column - left - (x.min() + x.max()) / 2) / (np.ptp(x) / 2)
        v = (row - (y.min() + y.max()) / 2) / (np.ptp(y) / 2)
        t = smooth((v + 0.75) / 1.6)[..., None]
        ink = dress.rgb(top) * (1 - t) + dress.rgb(bottom) * t
        ink = ink * (1 - 0.45 * step(np.hypot(u, v) - 0.86, 9))
        ink = ink * (1 - 0.72 * step(1 - np.hypot(u / pupil, (v + 0.02) / (pupil * 1.1)), 4))
        ink = ink + (255 - ink) * 0.95 * step(1 - np.hypot((u + 0.30) / light / 1.6, (v + 0.36) / light / 1.6), 3)
        half = (column >= left) & (column < left + wide // 2)
        out[half, :3] = ink[half]
    images.append(packed(out))
    m.update(image=len(images) - 1, factor=[1.0] * 4)
    m["toon"].update(shade_image=len(images) - 1, shade=[1.0] * 3)
    for other in cooked["materials"]:
        if "EyeHighlight" in other["name"]:
            other["factor"] = [1.0, 1.0, 1.0, 0.0]
