"""The photo studio (DESIGN 5.2, 7.14, 8.11; spec.STUDIO), the ground floor of the west house of the quay row, shut for some years: its door, its show window with the
framed photos, its other window behind a drawn curtain, the board over them, the sign in the shape of a camera (as Sora draws it, parts/home.py DRAWING), what is seen behind the door, and the darkroom (spec.DARKROOM) in the back of the house.

The house over it and the wall with its holes are the row's (look.py House, body); this piece is what stands in the holes, so a change of the studio bakes the studio. The leaf of
the door changes with the story and is a thing of the town file (tools/map/island/parts/studio.py). The hall behind it is dark on purpose: the light of the day falls through one
door, and what is seen is a counter and the end of a floor. Frame and units are the house's: u along the front, v into the house, z over the quay.
"""
import math
import random

from mathutils import Matrix

from island import spec

import kit

S, DARK = spec.STUDIO, spec.DARKROOM
BOARDS = (0.30, 0.24, 0.19)        # the floor and the counter, worn
INSIDE = (0.27, 0.25, 0.26)        # the walls of the hall: an old dark paper


def worn(colour):
    """A paint that nobody has renewed for some years: a third of the way to the grey of bare lime, a little darker."""
    return tuple(0.94 * (0.67 * c + 0.33 * g) for c, g in zip(colour, kit.BARE_LIME))


def door():
    """The hole of the door as look.openings names one: its middle, its width with its casing (the base course of the wall ends there), its height."""
    (u0, u1), wide = S["door"]["u"], S["casing"]
    return 0.5 * (u0 + u1), u1 - u0 + 2.0 * wide, S["door"]["h"]


def cuts():
    """What the studio cuts out of the block of the house (kit.cut_block): the door through to the hall, the hall, the niches of the windows and the darkroom."""
    H, z0 = S["hall"], S["hall"]["z"][0]
    boxes = [(*S["door"]["u"], -0.5, H["v"][0] + 0.05, z0, S["door"]["h"]), (*H["u"], *H["v"], *H["z"])]
    boxes += [(a, b, -0.5, S["niche"], S["sill"], S["head"]) for a, b in S["windows"]]
    boxes.append(tuple(e for o, s in zip(DARK["origin"], DARK["size"]) for e in (o, o + s)))
    return [(Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((u1 - u0, v1 - v0, z1 - z0, 1)), 0.0) for u0, u1, v0, v1, z0, z1 in boxes]


def hall(b, M):
    """The hall: a floor of boards, dark paper on the walls and the ceiling, a counter across its end."""
    (u0, u1), (v0, v1), (z0, z1), t = S["hall"]["u"], S["hall"]["v"], S["hall"]["z"], 0.02
    b.box(M["boards"], u0, u1, S["door"]["deep"] - 0.02, v1, z0 - 0.01, z0 + 0.012)
    for k in range(1, 9):                                                                    # the joints of its boards, from the door to the counter
        a = u0 + (u1 - u0) * k / 9
        b.box(M["inside"], a - 0.005, a + 0.005, S["door"]["deep"], v1, z0, z0 + 0.014)
    b.box(M["inside"], u0, u0 + t, v0, v1, z0, z1)
    b.box(M["inside"], u1 - t, u1, v0, v1, z0, z1)
    b.box(M["inside"], u0, u1, v1 - t, v1, z0, z1)
    b.box(M["inside"], u0, u1, v0, v1, z1 - t, z1)
    for a, c in ((u0, S["door"]["u"][0]), (S["door"]["u"][1], u1)):                              # the wall beside the door, from inside
        b.box(M["inside"], a, c, v0, v0 + t, z0, z1)
    c0, c1, top = S["hall"]["counter"]
    b.box(M["boards"], u0 + t, u1 - t, c0 + 0.04, c1, z0, top)
    b.box(M["boards"], u0 + t, u1 - t, c0, c1, top, top + 0.04)


LAP = 0.012                          # how far a casing stands into its hole


def frame(b, M, u0, u1, z0, foot=False):
    """A painted casing round a hole of the front, up to the line that all its heads share: `foot` for a window, which has a sill. WHY it laps into the hole: with its inner side
    in the plane of the wall's reveal the two faces fought for each pixel, and the edge of the hole was a saw."""
    out, back, z1, wide = 0.035, 0.06, S["head"], S["casing"]
    b.box(M["casing"], u0 - wide, u0 + LAP, -out, back, z0, z1)
    b.box(M["casing"], u1 - LAP, u1 + wide, -out, back, z0, z1)
    b.box(M["casing"], u0 - wide, u1 + wide, -out - 0.01, back, z1 - LAP, z1 + wide)
    if foot:
        P = spec.PLAIN["sill"]
        b.box(M["sill"], u0 - P["past"], u1 + P["past"], -P["out"], 0.10, z0 - P["h"], z0 + 0.008)       # a hair over the stone of its hole


def sash(b, M, u0, u1, across, middle=False):
    """The painted sash behind a window's casing: its four sides, a bar across it `across` over the sill, one up its middle when `middle`."""
    z0, z1, wide, v0, v1 = S["sill"], S["head"], 0.045, 0.055, 0.095
    for a, c in ((u0 - 0.01, u0 + wide), (u1 - wide, u1 + 0.01)):
        b.box(M["casing"], a, c, v0, v1, z0, z1)
    b.box(M["casing"], u0, u1, v0, v1 - 0.004, z0, z0 + wide)
    b.box(M["casing"], u0, u1, v0, v1 - 0.004, z1 - wide, z1 + 0.01)
    b.box(M["casing"], u0, u1, v0 + 0.004, v1 - 0.008, z0 + across - 0.015, z0 + across + 0.015)
    if middle:
        b.box(M["casing"], 0.5 * (u0 + u1) - 0.02, 0.5 * (u0 + u1) + 0.02, v0 + 0.002, v1 - 0.006, z0, z1)


# ---------------------------------------------------------------------------------------------------- the show window
SEPIA, SEPIA_DARK, SEPIA_MID, SKIN = (0.80, 0.71, 0.56), (0.30, 0.23, 0.18), (0.56, 0.45, 0.34), (0.90, 0.81, 0.67)      # the tones of old prints
# the prints in the window: the middle (u, z) from the window's middle and its sill, the size of the picture, what it shows
PRINTS = ((-0.25, 1.12, 0.32, 0.40, "one"), (0.23, 1.10, 0.36, 0.44, "two"), (-0.24, 0.56, 0.36, 0.28, "boat"), (0.24, 0.52, 0.28, 0.34, "gone"),
          (-0.32, 0.17, 0.17, 0.22, "one"), (-0.04, 0.17, 0.20, 0.22, "light"), (0.29, 0.17, 0.24, 0.20, "boat"))


def disc(b, mat, u, v, z, r, n=14):
    b.tube(mat, (u, v, z), (u, v - 0.003, z), r, n=n)


def sitter(b, M, u, v, z, h, dark=True):
    """One who sat for a portrait: a head and shoulders `h` high from the lower edge of the picture; nobody's likeness, a face has no features."""
    cloth = M["sepia_dark"] if dark else M["sepia_mid"]
    b.quad(cloth, [(u - 0.40 * h, v - 0.002, z), (u + 0.40 * h, v - 0.002, z), (u + 0.32 * h, v - 0.002, z + 0.34 * h), (u + 0.10 * h, v - 0.002, z + 0.48 * h),
                   (u - 0.10 * h, v - 0.002, z + 0.48 * h), (u - 0.32 * h, v - 0.002, z + 0.34 * h)])
    disc(b, M["sepia_dark"], u, v - 0.001, z + 0.76 * h, 0.23 * h)                             # the hair, and the face on it
    disc(b, M["skin"], u, v - 0.004, z + 0.70 * h, 0.17 * h)


def print_(b, M, u, z, w, h, what):
    """A framed print on the back of the window: the frame, its pale mount, the picture."""
    v = S["niche"] - 0.10
    if what == "gone":
        b.box(M["unfaded"], u - w / 2, u + w / 2, v + 0.026, v + 0.04, z - h / 2, z + h / 2)
        b.box(M["iron"], u - 0.006, u + 0.006, v, v + 0.03, z + h / 2 - 0.02, z + h / 2 - 0.008)              # its nail
        return
    b.box(M["frame"], u - w / 2 - 0.045, u + w / 2 + 0.045, v, v + 0.03, z - h / 2 - 0.045, z + h / 2 + 0.045)
    b.box(M["mount"], u - w / 2 - 0.022, u + w / 2 + 0.022, v - 0.004, v, z - h / 2 - 0.022, z + h / 2 + 0.022)
    b.box(M["sepia"], u - w / 2, u + w / 2, v - 0.008, v - 0.004, z - h / 2, z + h / 2)
    v, foot = v - 0.008, z - h / 2
    if what == "one":
        sitter(b, M, u, v, foot, 0.84 * h)
    elif what == "two":
        sitter(b, M, u - 0.17 * w, v, foot, 0.68 * h)
        sitter(b, M, u + 0.22 * w, v - 0.004, foot, 0.56 * h, dark=False)
    else:
        b.box(M["sepia_mid"], u - w / 2, u + w / 2, v - 0.002, v, foot, foot + 0.34 * h)             # the sea
        if what == "boat":
            b.quad(M["sepia_dark"], [(u - 0.18 * w, v - 0.004, foot + 0.24 * h), (u + 0.20 * w, v - 0.004, foot + 0.24 * h), (u + 0.28 * w, v - 0.004, foot + 0.38 * h), (u - 0.26 * w, v - 0.004, foot + 0.38 * h)])
            b.quad(M["skin"], [(u - 0.16 * w, v - 0.004, foot + 0.42 * h), (u + 0.18 * w, v - 0.004, foot + 0.42 * h), (u + 0.02 * w, v - 0.004, foot + 0.86 * h)])
        else:
            b.quad(M["sepia_dark"], [(u - 0.13 * w, v - 0.004, foot + 0.30 * h), (u + 0.13 * w, v - 0.004, foot + 0.30 * h), (u + 0.08 * w, v - 0.004, foot + 0.80 * h), (u - 0.08 * w, v - 0.004, foot + 0.80 * h)])
            disc(b, M["skin"], u, v - 0.004, foot + 0.84 * h, 0.10 * w)


def show_window(b, M, u0, u1):
    """The prints before a dark cloth, those of the lowest row on the floor of the window; one is gone, and the cloth is unfaded where it hung."""
    z0, z1, um = S["sill"], S["head"], 0.5 * (u0 + u1)
    b.box(M["backing"], u0, u1, S["niche"] - 0.07, S["niche"] - 0.04, z0, z1)
    b.box(M["frame"], u0, u1, 0.09, S["niche"] - 0.04, z0, z0 + 0.012)
    for u, z, w, h, what in PRINTS:
        print_(b, M, um + u, z0 + z, w, h, what)
    sash(b, M, u0, u1, 0.812)                                                                             # its bar between two rows of the prints


def curtained(b, M, u0, u1, rng):
    """The other window: a curtain of two halves drawn behind its bars."""
    z0, z1, um = S["sill"], S["head"], 0.5 * (u0 + u1)
    for a, c in ((u0 - 0.06, um + 0.03), (um - 0.03, u1 + 0.06)):
        kit.drape(b, M["curtain"], (a, 0.24, z1 + 0.06), (c, 0.24, z1 + 0.06), (0.0, -1.0), z1 - z0 + 0.42, rng, folds=4.0, cols=24, rows=5, depth=0.035)
    b.box(M["inside"], u0, u1, S["niche"] - 0.06, S["niche"] - 0.04, z0, z1)
    sash(b, M, u0, u1, 0.68 * (z1 - z0), middle=True)


# ---------------------------------------------------------------------------------------------------- the board, the sign, the pot
def board(b, M):
    """The board of the shop's name, over the door and the windows: a sheet of faded cream in a frame of the house's trim. Blank: its words are the author's."""
    (u0, u1), (z0, z1) = S["board"]["u"], S["board"]["z"]
    b.box(M["trim"], u0, u1, -0.06, 0.0, z0, z1)
    b.box(M["blank"], u0 + 0.06, u1 - 0.06, -0.075, -0.06, z0 + 0.06, z1 - 0.06)
    b.box(M["trim"], u0 - 0.05, u1 + 0.05, -0.16, 0.0, z1, z1 + 0.05)


def camera_sign(b, M):
    """An old camera of wood and brass on an iron arm, square to the front, so that it is seen by who comes along the quay from either side: a dark body, the finder on its top, a
    lens in a red ring on both faces."""
    u, z = S["sign"]["u"], S["sign"]["z"]
    long, thick, high = S["sign"]["size"]
    v = -S["sign"]["out"]
    top = z + 0.5 * high
    b.tube(M["iron"], (u, 0.0, top + 0.24), (u, v - 0.5 * long, top + 0.24), 0.018, n=6)
    b.tube(M["iron"], (u, 0.0, top - 0.12), (u, v + 0.5 * long, top + 0.24), 0.012, n=6)
    for s in (-0.2, 0.2):
        b.tube(M["iron"], (u, v + s, top), (u, v + s, top + 0.24), 0.009, n=5)
    b.box(M["body"], u - 0.5 * thick, u + 0.5 * thick, v - 0.5 * long, v + 0.5 * long, z - 0.5 * high, top)
    b.box(M["body"], u - 0.4 * thick, u + 0.4 * thick, v - 0.13, v + 0.13, top, top + 0.09)
    for s in (-1, 1):
        face = u + s * 0.5 * thick
        b.box(M["mount"], min(face, face + s * 0.012), max(face, face + s * 0.012), v - 0.5 * long + 0.025, v + 0.5 * long - 0.025, top - 0.10, top - 0.03)      # a pale band under its top
        b.tube(M["ring"], (face, v, z - 0.04), (face + s * 0.05, v, z - 0.04), 0.135, n=20)
        b.tube(M["mount"], (face, v, z - 0.04), (face + s * 0.058, v, z - 0.04), 0.095, n=20)
        b.tube(M["body"], (face, v, z - 0.04), (face + s * 0.066, v, z - 0.04), 0.070, n=20)


def dry_pot(b, M, rng):
    """A pot beside the door that nobody waters: earth and bare stalks, one broken."""
    (u, v), r = S["pot"], 0.15
    b.tube(M["pot"], (u, v, 0.0), (u, v, 1.5 * r), 0.75 * r, n=10, r2=r)
    b.tube(M["pot"], (u, v, 1.4 * r), (u, v, 1.7 * r), 1.1 * r, n=10)
    b.tube(M["earth"], (u, v, 1.6 * r), (u, v, 1.72 * r), 0.95 * r, n=10)
    for k in range(7):
        a, lean, tall = k * 2.4, rng.uniform(0.05, 0.16), rng.uniform(0.18, 0.36)
        foot = (u + 0.05 * math.cos(a), v + 0.05 * math.sin(a), 1.6 * r)
        tip = (foot[0] + lean * math.cos(a), foot[1] + lean * math.sin(a), foot[2] + tall)
        b.tube(M["dry"], foot, tip, 0.007, n=4)
        b.tube(M["dry"], tip, (tip[0] + 0.07 * math.cos(a + 0.8), tip[1] + 0.07 * math.sin(a + 0.8), tip[2] - 0.05), 0.012, n=4, r2=0.004)      # a withered head


# ---------------------------------------------------------------------------------------------------- the darkroom
def reds(name, light, both=False):
    """A colour of the darkroom, `light` 0 .. 1. WHY the red is in the paint as well as in the lamp: the light of the sky that every surface of the town takes is blue at night, and
    no wall keeps it out; on a paint without green and blue it shows as a dim red."""
    return kit.flat(name, (light, 0.16 * light, 0.12 * light), both=both)


def relative(b, M, u, v, z, h, hair, cloth):
    """One of the family in their photo, simple and painted: `h` from the lower edge to the top of the head, a head as wide as a painted child's drawing makes it. `hair`: "short" (a cap
    over the brow, the ears free, square shoulders and a collar), "long" or "tails"."""
    r, short = 0.030 if h > 0.17 else 0.026, hair == "short"
    top, slope = z + h - r, 1.30 if short else 0.95
    b.quad(M[cloth], [(u - 1.45 * r, v, z), (u + 1.45 * r, v, z), (u + slope * r, v, top - 1.05 * r), (u - slope * r, v, top - 1.05 * r)])
    if hair == "long":
        b.quad(M["print_dark"], [(u - 1.12 * r, v - 0.001, top - 1.9 * r), (u + 1.12 * r, v - 0.001, top - 1.9 * r), (u + 1.0 * r, v - 0.001, top + 0.2 * r), (u - 1.0 * r, v - 0.001, top + 0.2 * r)])
    if hair == "tails":
        for s in (-1, 1):
            disc(b, M["print_dark"], u + 1.25 * s * r, v - 0.001, top - 0.15 * r, 0.42 * r)
    if short:
        b.quad(M["print_pale"], [(u, v - 0.001, top - 1.75 * r), (u + 0.42 * r, v - 0.001, top - 1.05 * r), (u, v - 0.001, top - 0.90 * r), (u - 0.42 * r, v - 0.001, top - 1.05 * r)])      # the collar
        for s in (-1, 1):
            disc(b, M["print_pale"], u + 0.88 * s * r, v - 0.001, top - 0.16 * r, 0.17 * r, n=10)
    disc(b, M["print_dark"], u, v - 0.001, top + (0.24 if short else 0.10) * r, (0.88 if short else 1.05) * r, n=24)
    disc(b, M["print_pale"], u, v - 0.003, top - 0.12 * r, 0.84 * r, n=24)
    low, side = (0.42, 0.62) if short else (0.22, 0.80)
    b.quad(M["print_dark"], [(u - side * r, v - 0.0065, top + low * r), (u + side * r, v - 0.0065, top + low * r), (u + 0.42 * r, v - 0.0065, top + 0.80 * r), (u - 0.42 * r, v - 0.0065, top + 0.80 * r)])      # the fringe
    for s in (-1, 1):
        disc(b, M["print_dark"], u + 0.34 * s * r, v - 0.004, top - 0.12 * r, 0.10 * r, n=10)
    smile = [(u + r * x, v - 0.007, top - r * y) for x, y in ((-0.26, 0.42), (0.0, 0.56), (0.26, 0.42), (0.0, 0.50))]
    b.quad(M["print_dark"], smile)


def family(b, M):
    """The old photo of the family of four: the parents behind, the two girls before them, the sea and the lighthouse at their backs. Its frame is pale with a dark line inside, so that it
    stands off the red wall."""
    u, z, size = DARK["photo"]
    wall = DARK["size"][1] - 0.02
    k = 0.5 * size
    for mat, more, near, far in (("print_sky", 0.045, 0.030, 0.0), ("print_dark", 0.028, 0.032, 0.030), ("print_pale", 0.020, 0.034, 0.032)):
        b.box(M[mat], u - k - more, u + k + more, wall - near, wall - far, z - k - more, z + k + more)
    v = wall - 0.037
    b.box(M["print_sky"], u - k, u + k, v, wall - 0.034, z - k, z + k)
    b.box(M["print_sea"], u - k, u + k, v - 0.001, v, z - k, z - 0.10 * size)                               # the sea
    b.quad(M["print_pale"], [(u + 0.38 * size, v - 0.002, z - 0.10 * size), (u + 0.46 * size, v - 0.002, z - 0.10 * size), (u + 0.44 * size, v - 0.002, z + 0.22 * size), (u + 0.40 * size, v - 0.002, z + 0.22 * size)])
    disc(b, M["print_dark"], u + 0.42 * size, v - 0.001, z + 0.24 * size, 0.030 * size)
    foot = z - k
    relative(b, M, u - 0.078, v - 0.004, foot, 0.250, "short", "print_coat")
    relative(b, M, u + 0.018, v - 0.005, foot, 0.222, "long", "print_cloth")
    relative(b, M, u - 0.026, v - 0.013, foot + 0.004, 0.128, "long", "print_pale")
    relative(b, M, u + 0.062, v - 0.014, foot + 0.004, 0.102, "tails", "print_sky")


def tray(b, M, u, v, z, print_in):
    """A developing tray `z` high on the bench: a rim, the bath in it, a sheet of paper in the bath when `print_in`."""
    a, d, t = 0.20, 0.15, 0.012
    b.box(M["dark_pale"], u - a, u + a, v - d, v + d, z, z + 0.012)
    for u0, u1, v0, v1 in ((u - a, u + a, v - d, v - d + t), (u - a, u + a, v + d - t, v + d), (u - a, u - a + t, v - d, v + d), (u + a - t, u + a, v - d, v + d)):
        b.box(M["dark_pale"], u0, u1, v0, v1, z, z + 0.065)
    b.box(M["dark_bath"], u - a + t, u + a - t, v - d + t, v + d - t, z + 0.012, z + 0.040)
    if print_in:
        b.box(M["dark_paper"], u - 0.09, u + 0.09, v - 0.065, v + 0.065, z + 0.040, z + 0.043)
        b.box(M["print_mid"], u - 0.075, u + 0.075, v - 0.050, v + 0.050, z + 0.043, z + 0.045)


def enlarger(b, M, u, v, z):
    """The enlarger at the end of the bench: its board, the column, the head with the bellows and the lens."""
    b.box(M["dark_wood"], u - 0.19, u + 0.19, v - 0.20, v + 0.16, z, z + 0.03)
    b.box(M["dark_iron"], u - 0.02, u + 0.02, v + 0.09, v + 0.13, z + 0.03, z + 0.74)
    b.box(M["dark_iron"], u - 0.03, u + 0.03, v - 0.04, v + 0.13, z + 0.50, z + 0.55)
    b.tube(M["dark_iron"], (u, v - 0.06, z + 0.40), (u, v - 0.06, z + 0.55), 0.045, n=12, r2=0.075)
    b.tube(M["dark_iron"], (u, v - 0.06, z + 0.55), (u, v - 0.06, z + 0.74), 0.085, n=14)
    b.tube(M["dark_iron"], (u, v - 0.06, z + 0.74), (u, v - 0.06, z + 0.78), 0.085, n=14, r2=0.04)


def drying(b, M):
    """The line along the bench with the prints that were never taken down, held by clips; none hangs before the family's photo."""
    (long, _deep, _high), (v, z) = DARK["size"], DARK["line"]
    b.tube(M["dark_pale"], (0.02, v, z), (long - 0.02, v, z), 0.004, n=5)
    for k, (u, w, h) in enumerate(((0.22, 0.15, 0.20), (0.48, 0.20, 0.15), (0.76, 0.15, 0.20), (1.02, 0.15, 0.20), (2.16, 0.20, 0.15), (2.42, 0.15, 0.20))):
        top = z - 0.015
        b.box(M["dark_paper"], u - w / 2, u + w / 2, v - 0.002, v + 0.002, top - h, top)
        b.box(M["print_sky"], u - w / 2 + 0.012, u + w / 2 - 0.012, v - 0.004, v - 0.002, top - h + 0.012, top - 0.012)
        b.box(M["print_mid"], u - w / 2 + 0.012, u + w / 2 - 0.012, v - 0.006, v - 0.004, top - h + 0.012, top - (0.55 + 0.06 * (k % 3)) * h)
        if k % 2:
            b.quad(M["print_pale"], [(u - 0.03, v - 0.008, top - 0.62 * h), (u + 0.03, v - 0.008, top - 0.62 * h), (u + 0.004, v - 0.008, top - 0.25 * h), (u - 0.004, v - 0.008, top - 0.25 * h)])
        else:
            disc(b, M["print_pale"], u + 0.02, v - 0.006, top - 0.36 * h, 0.022)
        b.box(M["dark_wood"], u - 0.008, u + 0.008, v - 0.012, v + 0.012, top - 0.02, z + 0.02)


def darkroom(house, rng):
    """The room where their mother developed her photos (spec.DARKROOM), as the red lamp shows it: the bench with its trays and the enlarger, the prints on the line, the family over it, a
    shelf of boxes, the curtain before its door."""
    M = dict(wall=reds("wash_dark", 0.50), floor=reds("bench_dark_floor", 0.36), joint=reds("bench_dark_joint", 0.18), dark_wood=reds("bench_dark", 0.30), dark_top=reds("bench_dark_top", 0.36), dark_iron=reds("iron_dark", 0.16),
             dark_pale=reds("casing_dark_pale", 0.80), dark_paper=reds("casing_dark_paper", 1.0), dark_bath=reds("casing_dark_bath", 0.16), dark_cloth=reds("cloth_dark", 0.22, both=True), glass=reds("lamp_glass_dark", 1.0),
             print_dark=reds("casing_print_dark", 0.14), print_mid=reds("casing_print_mid", 0.50), print_coat=reds("casing_print_coat", 0.47), print_sea=reds("casing_print_sea", 0.66), print_cloth=reds("casing_print_cloth", 0.52), print_sky=reds("casing_print_sky", 0.84), print_pale=reds("casing_print_pale", 1.0))
    b = kit.Builder(house.frame @ Matrix.Translation(DARK["origin"]))
    (long, deep, high), t = DARK["size"], 0.02
    b.box(M["floor"], 0, long, 0, deep, -0.01, 0.012)                                                     # over the floor of the cut, which has the wall's blue
    for k in range(1, 13):
        b.box(M["joint"], 0, long, 0.2 * k - 0.004, 0.2 * k + 0.004, 0.0, 0.014)
    b.box(M["wall"], 0, long, 0, deep, high - t, high)
    for u0, u1, v0, v1 in ((0, t, 0, deep), (long - t, long, 0, deep), (0, long, 0, t), (0, long, deep - t, deep)):
        b.box(M["wall"], u0, u1, v0, v1, 0, high)
        b.box(M["dark_wood"], u0 - (0 if u0 == 0 else 0.012), u1 + (0 if u1 == long else 0.012), v0 - (0 if v0 == 0 else 0.012), v1 + (0 if v1 == deep else 0.012), 0, 0.10)      # the skirting
    u0, u1, wide, top = DARK["bench"]
    front = deep - t - wide
    b.box(M["dark_top"], u0, u1, front - 0.02, deep - t, top - 0.04, top)
    for u in (u0 + 0.05, u1 - 0.11):
        for v in (front + 0.02, deep - 0.12):
            b.box(M["dark_wood"], u, u + 0.06, v, v + 0.06, 0, top - 0.04)
    b.box(M["dark_wood"], u0 + 0.05, u1 - 0.05, front + 0.04, deep - 0.06, 0.24, 0.27)                       # the shelf under it, with the bottles of the baths
    for k, u in enumerate((1.05, 1.22, 1.40, 1.95, 2.12)):
        b.tube(M["dark_iron" if k % 2 else "dark_top"], (u, front + 0.18, 0.27), (u, front + 0.18, 0.47), 0.055, n=10)
        b.tube(M["dark_pale"], (u, front + 0.18, 0.47), (u, front + 0.18, 0.53), 0.022, n=8)
    enlarger(b, M, 0.93, front + 0.32, top)
    for k, u in enumerate((1.38, 1.82, 2.26)):
        tray(b, M, u, front + 0.26, top, k == 1)
    drying(b, M)
    family(b, M)
    a, d, h = DARK["lamp"]["at"]                                                                          # the lamp: a round housing on a cord, its glass under it
    b.tube(M["dark_iron"], (a, d, h + 0.10), (a, d, high - t), 0.008, n=5)
    b.tube(M["dark_iron"], (a, d, h + 0.04), (a, d, h + 0.13), 0.085, n=14, r2=0.05)
    b.tube(M["glass"], (a, d, h - 0.07), (a, d, h + 0.04), 0.055, n=14, r2=0.075)
    b.box(M["dark_wood"], long - t - 0.22, long - t, 0.75, 2.0, 1.45, 1.48)                                 # a shelf of the boxes of paper on the east wall
    for v, w, tall, tone_ in ((0.90, 0.20, 0.10, "dark_pale"), (0.90, 0.18, 0.18, "dark_top"), (1.22, 0.24, 0.14, "print_mid"), (1.55, 0.18, 0.22, "dark_top"), (1.80, 0.20, 0.09, "dark_pale")):
        b.box(M[tone_], long - t - 0.19, long - t - 0.02, v - w / 2, v + w / 2, 1.48, 1.48 + tall)
    b.box(M["dark_wood"], t, t + 0.04, 0.95, 2.05, 2.08, 2.12)                                             # the door on the west wall, behind a curtain that keeps the light out
    kit.drape(b, M["dark_cloth"], (t + 0.07, 0.98, 2.08), (t + 0.07, 2.02, 2.08), (1.0, 0.0), 2.44, rng, folds=5.0, cols=30, rows=6, depth=0.05)
    b.objects("darkroom", smooth=("cloth_dark",), moment="A")


def build(M, house):
    """The studio's piece, in the frame of its house (look.House)."""
    flat = kit.flat
    M = dict(M, trim=flat("trim_studio", worn(house.trim)), casing=flat("casing_studio", worn(kit.PAINT)), sill=flat("stone_sill", kit.STONE), boards=flat("boards_studio", BOARDS),
             inside=flat("wash_studio_inside", INSIDE), sepia=flat("casing_sepia", SEPIA), sepia_dark=flat("casing_sepia_dark", SEPIA_DARK), sepia_mid=flat("casing_sepia_mid", SEPIA_MID),
             skin=flat("casing_sepia_skin", SKIN), mount=flat("casing_mount", (0.93, 0.90, 0.82)), frame=flat("bench_frame", (0.34, 0.22, 0.14)),
             backing=flat("cloth_backing", (0.42, 0.28, 0.27)), unfaded=flat("cloth_unfaded", (0.24, 0.10, 0.13)), curtain=flat("cloth_curtain", (0.60, 0.44, 0.42), both=True), blank=flat("casing_blank", (0.80, 0.75, 0.64)),
             body=flat("casing_camera", (0.13, 0.15, 0.19)), ring=flat("trim_camera_ring", (0.72, 0.25, 0.18)), earth=flat("bench_earth", (0.28, 0.22, 0.17)), dry=flat("bench_dry", (0.52, 0.42, 0.27)))
    rng = random.Random(61)
    b = kit.Builder(house.frame)
    hall(b, M)
    u0, u1 = S["door"]["u"]
    frame(b, M, u0, u1, 0.0)
    b.box(M["stone"], u0 - 0.12, u1 + 0.12, -0.22, S["door"]["deep"] - 0.02, -0.05, 0.03)                   # the threshold
    show, other = S["windows"]
    for a, c in S["windows"]:
        frame(b, M, a, c, S["sill"], foot=True)
    show_window(b, M, *show)
    curtained(b, M, *other, rng)
    board(b, M)
    camera_sign(b, M)
    dry_pot(b, M, rng)
    b.objects("studio", smooth=("cloth_curtain",), moment="A")
    darkroom(house, rng)
