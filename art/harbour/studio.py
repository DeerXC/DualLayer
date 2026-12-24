"""The photo studio (DESIGN 5.2, 7.14, 8.11; spec.STUDIO), the ground floor of the west house of the quay row: its door, its two shop windows and what is seen behind the door.

The house over it and the wall with its holes are the row's (look.py House, body); this piece is what stands in the holes, so a change of the studio bakes the studio. The leaf of
the door changes with the story and is a thing of the town file (tools/map/island/parts/studio.py). The hall behind it is dark on purpose: the light of the day falls through one
door, and what is seen is a counter and the end of a floor. Frame and units are the house's: u along the front, v into the house, z over the quay.
"""
from mathutils import Matrix

from island import spec

import kit

S = spec.STUDIO
BOARDS = (0.30, 0.24, 0.19)        # the floor and the counter, worn
INSIDE = (0.27, 0.25, 0.26)        # the walls of the hall: an old dark paper


def door():
    """The hole of the door as look.openings names one: its middle, its width with its casing (the base course of the wall ends there), its height."""
    (u0, u1), wide = S["door"]["u"], S["door"]["casing"]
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


def frame(b, M, u0, u1, z0, z1, wide, past, foot=False):
    """A painted casing round a hole of the front, its head `past` it to each side: `foot` for a window, which has one under it too."""
    out = 0.035
    b.box(M["casing"], u0 - wide, u0, -out, 0.03, z0, z1)
    b.box(M["casing"], u1, u1 + wide, -out, 0.03, z0, z1)
    b.box(M["casing"], u0 - wide - 0.5 * past, u1 + wide + 0.5 * past, -out - 0.02, 0.03, z1, z1 + wide)
    b.box(M["casing"], u0 - wide - past, u1 + wide + past, -out - 0.06, 0.0, z1 + wide, z1 + wide + 0.04)
    if foot:
        P = spec.PLAIN["sill"]
        b.box(M["sill"], u0 - P["past"], u1 + P["past"], -P["out"], 0.10, z0 - P["h"], z0)


def boarded(b, M, u0, u1, z0, z1):
    """A shop window shut up: four panels of the house's trim in its hole, each with a raised field, a bar of iron across them."""
    n = 4
    for k in range(n):
        a, c = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        b.box(M["trim"], a + 0.006, c - 0.006, 0.10, 0.14, z0, z1)
        for lo, hi in ((z0 + 0.08, z0 + 0.46 * (z1 - z0)), (z0 + 0.54 * (z1 - z0), z1 - 0.08)):
            b.box(M["trim"], a + 0.05, c - 0.05, 0.08, 0.10, lo, hi)
    b.box(M["iron"], u0 + 0.02, u1 - 0.02, 0.055, 0.075, 0.5 * (z0 + z1) - 0.025, 0.5 * (z0 + z1) + 0.025)


def build(M, house):
    """The studio's piece, in the frame of its house (look.House)."""
    M = dict(M, trim=kit.flat("trim_studio", house.trim), casing=kit.flat("casing_studio", kit.PAINT), sill=kit.flat("stone_sill", kit.STONE),
             boards=kit.flat("boards_studio", BOARDS), inside=kit.flat("wash_studio_inside", INSIDE))
    b = kit.Builder(house.frame)
    hall(b, M)
    (u0, u1), h = S["door"]["u"], S["door"]["h"]
    frame(b, M, u0, u1, 0.0, h, S["door"]["casing"], 0.07)
    b.box(M["stone"], u0 - 0.12, u1 + 0.12, -0.22, S["door"]["deep"] - 0.02, -0.05, 0.03)                   # the threshold
    for a, c in S["windows"]:
        frame(b, M, a, c, S["sill"], S["head"], 0.07, 0.04, foot=True)
        boarded(b, M, a, c, S["sill"], S["head"])
    b.objects("studio", moment="A")
