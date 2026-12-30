"""The materials of the town file: a role and a colour make one; the colour is fitted to the palette of each moment (island/palette.py, docs/DESIGN.md 6.2), and B is
fitted from the colour of A unless a thing has a colour of its own in B.
"""
import math

import numpy as np

from island import mesh as M
from island import palette as P

# the colour of what a thing is made of (sRGB in A); in B it is fitted from A, unless it has a colour of its own
THING_COLOURS = {"aerial": ((0.93, 0.89, 0.79), None), "awning": ((0.44, 0.33, 0.22), None), "candles": ((0.72, 0.66, 0.57), None), "gate": ((0.20, 0.21, 0.23), None), "leaf": ((0.36, 0.50, 0.50), None), "mud": ((0.25, 0.20, 0.15), None), "studio leaf": ((0.56, 0.24, 0.19), None), "tin": ((0.62, 0.25, 0.21), None), "radio": ((0.40, 0.46, 0.42), None), "crate": ((0.62, 0.44, 0.24), None), "stone": ((0.72, 0.66, 0.56), None), "mark": ((0.96, 0.86, 0.55), (0.74, 0.70, 0.50)),
                 "block": ((0.76, 0.70, 0.60), None), "rubble": ((0.58, 0.54, 0.48), (0.30, 0.31, 0.34)), "slats": ((0.5, 0.36, 0.22), (0.2, 0.18, 0.17)),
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


def chroma_cap(moment, role=None):
    """The most chroma a material of `role` keeps in `moment` (palette ALBEDO chroma, or its role's own in chroma_of)."""
    p = P.ALBEDO[moment]
    return p.get("chroma_of", {}).get(role, p["chroma"])


def fit(colour, moment, own=False, role=None):
    """A colour of A (sRGB) as a material of `moment`, after island/palette.py ALBEDO: the lightness kept (in B a share of it, unless the colour is B's own, `own`), the
    hue its own (6.2), the chroma capped (by its role's cap), and that of a violet or blue plaster lowered (`cool`); a role of `turn_of` has its hue turned by that much."""
    p = P.ALBEDO[moment]
    L, C, h = to_lch(colour)
    if not own:
        L *= p.get("lightness", 1.0) * p.get("wet_of", {}).get(role, 1.0)
    C = min(C, chroma_cap(moment, role))
    cool = p["cool"]
    if role == cool["role"]:                             # the light of the shade is blue itself: a wall near its hue keeps less of its own
        off = abs((h - cool["hue"] + 180.0) % 360.0 - 180.0)
        C *= 1.0 - (1.0 - cool["keep"]) * max(0.0, 1.0 - off / cool["wide"])
    h += p.get("turn_of", {}).get(role, 0.0)
    return from_lab(L, C * math.cos(math.radians(h)), C * math.sin(math.radians(h)))


def lit_colour(colour, moment):
    """What shines (lamp glass, lit windows, fair bulbs) in `moment`: its own lightness, the hue and chroma of the moment's one warm accent (palette ACCENT)."""
    L, _C, _h = to_lch(colour)
    _L, a, b = _LAB @ np.cbrt(_LMS @ to_linear(hex_colour(P.ACCENT[moment])))
    return from_lab(L, a, b)


def accent(moment):
    return hex_colour(P.ACCENT[moment])


PART = 0.02                     # a channel as a part of the brightest is rounded to this (Materials.many)


class Materials:
    """The materials of the file: a role and a colour of A make one (the colour is rounded, so that the cells of the ground and the plasters of the houses are a few hundred)."""

    def __init__(self, out):
        self.out = out
        self.count = {}
        self.made = {}              # (role, the colour in steps, the step): the index of the material, one for every mesh that has that colour

    def many(self, roles, cols, step=M.COLOUR_STEP):
        """The material index for each (role, colour) row, made as needed. The brightest channel is rounded to `step` and the other two as parts of it, to `PART`: rounded each by itself, two
        tones of one stone came out in two hues, a pink slab beside a yellow one."""
        cols = np.clip(np.asarray(cols, float).reshape(-1, 3), 0.0, 1.0)
        light = np.maximum(cols.max(axis=1, keepdims=True), 1e-6)
        key = np.concatenate([np.asarray(roles, np.int64)[:, None], np.rint(light / step).astype(np.int64), np.rint(cols / light / PART).astype(np.int64)], axis=1)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        made = []
        for row in uniq:
            known = (*row.tolist(), step)
            if known in self.made:
                made.append(self.made[known])
                continue
            role = M.ROLES[row[0]]
            n = self.count[role] = self.count.get(role, 0) + 1
            a = tuple(float(c) for c in np.clip(row[1] * step * row[2:] * PART, 0, 1))
            lit = role == "lit"
            made.append(self.out.add_material("%s %d" % (role, n), *self.pair(a, None, lit, role)))
            self.made[known] = made[-1]
        return np.asarray(made, np.uint16)[inv.reshape(-1)]

    @staticmethod
    def pair(a, b, lit=False, role=None):
        """The colours of A and B and whether each shines: what shines takes the warm accent; everything else is fitted to the palette of its moment."""
        if lit:
            return lit_colour(a, "A"), lit_colour(b or a, "B"), True, True
        return fit(a, "A", role=role), fit(b, "B", own=True, role=role) if b else fit(a, "B", role=role), False, False

    def night_glass(self, a):
        """The glass that glows at the storm night (spec.WINDOWS night): glass in A, in B as bright as a lamp's glass in the warm accent of what shines. Its
        name starts with "glass", so the game draws it as a window (Town.h)."""
        return self.out.add_material("glass night", fit(a, "A", role="glass"), lit_colour(THING_COLOURS["lamp"][0], "B"), False, True)

    def sail_light(self, colour, own):
        """What shines on the festival's stage with the lamps behind its sail, whatever the lights of the island do. `own`: the colour as it is (the sail), else in the one warm accent. The
        name says it to the game. KEEP IN SYNC: IsSailLight in src/scene/TownBake.h."""
        a, b = (colour, colour) if own else (lit_colour(colour, "A"), lit_colour(colour, "B"))
        return self.out.add_material("lit sail %02x%02x%02x" % tuple(round(255 * c) for c in colour), a, b, True, True)

    def plain(self, name, a, b=None):
        return self.out.add_material(name, *self.pair(a, b))

    def thing(self, name):
        a, b, *shines = THING_COLOURS[name]
        sa, sb = shines or (False, False)
        fa, fb, _sa, _sb = self.pair(a, b)
        return self.out.add_material(name, lit_colour(a, "A") if sa else fa, lit_colour(b or a, "B") if sb else fb, sa, sb)
