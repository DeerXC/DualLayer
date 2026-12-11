"""The materials of the town file: a role and a colour make one; the colour is fitted to the palette of each moment (island/palette.py, docs/DESIGN.md 6.10), and B is
fitted from the colour of A unless a thing has a colour of its own in B (docs/CONVENTIONS.md: one palette, B derived).
"""
import math

import numpy as np

from island import mesh as M
from island import palette as P

# the colour of what a thing is made of (sRGB in A); in B it is fitted from A, unless it has a colour of its own
THING_COLOURS = {"crate": ((0.62, 0.44, 0.24), None), "stone": ((0.72, 0.66, 0.56), None), "paper": ((0.93, 0.90, 0.80), None), "keeper": ((0.35, 0.38, 0.52), None),
                 "iron": ((0.24, 0.22, 0.21), None), "wreck": ((0.34, 0.26, 0.19), (0.30, 0.23, 0.17)), "boat": ((0.60, 0.36, 0.22), None), "wood": ((0.52, 0.37, 0.22), None),
                 "mark": ((0.96, 0.86, 0.55), (0.74, 0.70, 0.50)),
                 "block": ((0.76, 0.70, 0.60), None), "rubble": ((0.58, 0.54, 0.48), (0.30, 0.31, 0.34)), "slats": ((0.5, 0.36, 0.22), (0.2, 0.18, 0.17)), "stain": ((0.3, 0.22, 0.16), (0.08, 0.08, 0.1)),
                 "plank": ((0.80, 0.68, 0.50), None), "tar": ((0.14, 0.12, 0.11), None),
                 "pot": ((0.72, 0.42, 0.28), None), "box": ((0.42, 0.3, 0.2), None), "olive": ((0.36, 0.28, 0.2), None), "leaves": ((0.46, 0.56, 0.34), None),
                 "cleat": ((0.86, 0.66, 0.22), (0.50, 0.42, 0.22)), "rope": ((0.20, 0.15, 0.10), (0.12, 0.11, 0.10)), "wheel": ((0.86, 0.66, 0.22), (0.46, 0.40, 0.24)),
                 "lamp": ((1.0, 0.78, 0.44), (1.0, 0.78, 0.44), False, True)}      # the fourth and fifth numbers of a colour: it shines in A, in B


def to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(np.asarray(c, float), 0.0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


# OKLab (Ottosson 2020): linear sRGB to a cone response, a cube root (lightness is seen as a root of the light), then to lightness and two opponent axes
_LMS = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
_LAB = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])


def to_lch(srgb):
    """sRGB (0..1) to OKLab lightness, chroma and hue (degrees)."""
    L, a, b = _LAB @ np.cbrt(_LMS @ to_linear(srgb))
    return float(L), math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360.0


def from_lab(L, a, b):
    """OKLab back to sRGB, clipped to what the screen shows."""
    lms = np.linalg.solve(_LAB, [L, a, b]) ** 3
    return tuple(float(x) for x in np.clip(to_srgb(np.linalg.solve(_LMS, lms)), 0.0, 1.0))


def hex_colour(h):
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def _turn(h, to, amount):
    """The hue h moved `amount` of the shorter way round toward `to`."""
    d = (to - h + 180.0) % 360.0 - 180.0
    return (h + amount * d) % 360.0


def chroma_cap(moment, role=None):
    """The most chroma a material of `role` keeps in `moment` (palette ALBEDO chroma, or its role's own in chroma_of)."""
    p = P.ALBEDO[moment]
    return p.get("chroma_of", {}).get(role, p["chroma"])


def fit(colour, moment, own=False, role=None):
    """A colour of A (sRGB) as a material of `moment`, after island/palette.py ALBEDO: the lightness kept (in B a share of it, unless the colour is B's own, `own`), the
    hue pulled toward the moment's nearest hue, the chroma capped (by its role's cap), a dark mixed toward the moment's deep blue-violet."""
    p = P.ALBEDO[moment]
    L, C, h = to_lch(colour)
    if not own:
        L *= p.get("lightness", 1.0)
    near = min(p["hues"], key=lambda t: abs((t - h + 180.0) % 360.0 - 180.0))
    h = _turn(h, near, p["pull"])
    C = min(C, chroma_cap(moment, role))
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    dark_l, dark_h, dark_c = p["dark"]
    if L < dark_l:                               # mixed (in the a, b plane, so no hue is crossed on the way) toward the moment's dark: 0 at the edge of the darks, all of it at black
        k = 1.0 - L / dark_l
        a = (1.0 - k) * a + k * dark_c * math.cos(math.radians(dark_h))
        b = (1.0 - k) * b + k * dark_c * math.sin(math.radians(dark_h))
    return from_lab(L, a, b)


def lit_colour(colour, moment):
    """What shines (lamp glass, lit windows, fair bulbs) in `moment`: its own lightness, the hue and chroma of the moment's one warm accent (palette ACCENT)."""
    L, _C, _h = to_lch(colour)
    _L, a, b = _LAB @ np.cbrt(_LMS @ to_linear(hex_colour(P.ACCENT[moment])))
    return from_lab(L, a, b)


def light_of(moment):
    """The light of `moment` for the town file (dlt.py LIGHT order but colours): the sun and the bounce are the key frame's colour over the reference wall, scaled to its level;
    the sky's two colours are its own (the shade is lit by them in the game: src/render/LightingSettings.h SkyLightOf)."""
    p = P.LIGHT[moment]
    wall = to_linear(hex_colour(P.REFERENCE_WALL))
    lum = np.array([0.2126, 0.7152, 0.0722])

    def light(key):
        hexc, level = p[key]
        c = to_linear(hex_colour(hexc)) / wall
        c *= level / float(c @ lum)
        return tuple(round(float(x), 4) for x in to_srgb(c))
    return dict(sun=light("sun"), bounce=light("bounce"), sky_top=hex_colour(p["sky_top"]), horizon=hex_colour(p["horizon"]),
                fog=p["fog"], mist=p["mist"])


def accent(moment):
    return hex_colour(P.ACCENT[moment])


class Materials:
    """The materials of the file: a role and a colour of A make one (the colour is rounded, so that the cells of the ground and the plasters of the houses are a few hundred)."""

    def __init__(self, out):
        self.out = out
        self.count = {}

    def many(self, roles, cols, step=M.COLOUR_STEP):
        """The material index for each (role, colour) row, made as needed."""
        key = np.concatenate([np.asarray(roles, np.int64)[:, None], np.rint(np.asarray(cols, float) / step).astype(np.int64)], axis=1)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        made = []
        for row in uniq:
            role = M.ROLES[row[0]]
            n = self.count[role] = self.count.get(role, 0) + 1
            a = tuple(float(c) for c in np.clip(row[1:] * step, 0, 1))
            lit = role == "lit"
            made.append(self.out.add_material("%s %d" % (role, n), *self.pair(a, None, lit, role)))
        return np.asarray(made, np.uint16)[inv.reshape(-1)]

    @staticmethod
    def pair(a, b, lit=False, role=None):
        """The colours of A and B and whether each shines: what shines takes the warm accent; everything else is fitted to the palette of its moment."""
        if lit:
            return lit_colour(a, "A"), lit_colour(b or a, "B"), True, True
        return fit(a, "A", role=role), fit(b, "B", own=True, role=role) if b else fit(a, "B", role=role), False, False

    def plain(self, name, a, b=None):
        return self.out.add_material(name, *self.pair(a, b))

    def thing(self, name):
        a, b, *shines = THING_COLOURS[name]
        sa, sb = shines or (False, False)
        fa, fb, _sa, _sb = self.pair(a, b)
        return self.out.add_material(name, lit_colour(a, "A") if sa else fa, lit_colour(b or a, "B") if sb else fb, sa, sb)
