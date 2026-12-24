"""The photo studio (DESIGN 5.2, 7.14, 8.11; spec.STUDIO), the ground floor of the west house of the quay row, shut for some years: its door, its show window with the
framed photos, its other window behind a drawn curtain, the board over them, the sign in the shape of a camera (as Sora draws it, parts/home.py DRAWING) and what is seen behind the door.

The house over it and the wall with its holes are the row's (look.py House, body); this piece is what stands in the holes, so a change of the studio bakes the studio. The leaf of
the door changes with the story and is a thing of the town file (tools/map/island/parts/studio.py). The hall behind it is dark on purpose: the light of the day falls through one
door, and what is seen is a counter and the end of a floor. Frame and units are the house's: u along the front, v into the house, z over the quay.
"""
import math
import random

from mathutils import Matrix

from island import spec

import kit

S = spec.STUDIO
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
    """What the studio cuts out of the block of the house (kit.cut_block): the door through to the hall, the hall and the niches of the windows."""
    H, z0 = S["hall"], S["hall"]["z"][0]
    boxes = [(*S["door"]["u"], -0.5, H["v"][0] + 0.05, z0, S["door"]["h"]), (*H["u"], *H["v"], *H["z"])]
    boxes += [(a, b, -0.5, S["niche"], S["sill"], S["head"]) for a, b in S["windows"]]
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


def frame(b, M, u0, u1, z0, foot=False):
    """A painted casing round a hole of the front, up to the line that all its heads share: `foot` for a window, which has a sill."""
    out, z1, wide = 0.035, S["head"], S["casing"]
    b.box(M["casing"], u0 - wide, u0, -out, 0.03, z0, z1)
    b.box(M["casing"], u1, u1 + wide, -out, 0.03, z0, z1)
    b.box(M["casing"], u0 - wide, u1 + wide, -out - 0.01, 0.03, z1, z1 + wide)
    if foot:
        P = spec.PLAIN["sill"]
        b.box(M["sill"], u0 - P["past"], u1 + P["past"], -P["out"], 0.10, z0 - P["h"], z0)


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
    b.box(M["frame"], u0, u1, 0.06, S["niche"] - 0.04, z0, z0 + 0.012)
    for u, z, w, h, what in PRINTS:
        print_(b, M, um + u, z0 + z, w, h, what)
    b.box(M["casing"], u0 - 0.03, u1 + 0.03, 0.05, 0.08, z0 + 0.80, z0 + 0.825)                        # the one bar of its glass, between two rows


def curtained(b, M, u0, u1, rng):
    """The other window: a curtain of two halves drawn behind its bars."""
    z0, z1, um = S["sill"], S["head"], 0.5 * (u0 + u1)
    for a, c in ((u0 - 0.06, um + 0.03), (um - 0.03, u1 + 0.06)):
        kit.drape(b, M["curtain"], (a, 0.24, z1 + 0.06), (c, 0.24, z1 + 0.06), (0.0, -1.0), z1 - z0 + 0.42, rng, folds=4.0, cols=24, rows=5, depth=0.035)
    b.box(M["inside"], u0, u1, S["niche"] - 0.06, S["niche"] - 0.04, z0, z1)
    b.box(M["casing"], um - 0.025, um + 0.025, 0.06, 0.10, z0 - 0.03, z1 + 0.03)
    b.box(M["casing"], u0 - 0.04, u1 + 0.04, 0.06, 0.10, z0 + 0.66 * (z1 - z0), z0 + 0.66 * (z1 - z0) + 0.045)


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
