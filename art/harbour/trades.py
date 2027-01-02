"""The rooms behind the five open arches of the quay (DESIGN 6.5, 6.12; spec.TRADES): what a house's block loses for them, and what they are lined with.

The leaves of the doors and the goods change with the moment, so they are the generator's (tools/map/island/parts/trades.py); these walls stand in every moment, and the occlusion of
the bake makes a room of them: darker into its corners and away from the arch. Frame: u along the front, v into the house, heights over `z0`, the quay in the frame of the caller.
"""
import math

from mathutils import Matrix

from island import spec

import kit

# the walls over the dado, the dado, the boards of the floor: each trade a hue of its own, so that the five are told apart from across the quay
LOOKS = dict(boats=((0.80, 0.80, 0.74), (0.42, 0.55, 0.60), (0.52, 0.42, 0.31)), joiner=((0.86, 0.80, 0.66), (0.66, 0.48, 0.32), (0.58, 0.45, 0.31)),
             cafe=((0.90, 0.82, 0.66), (0.26, 0.44, 0.40), (0.46, 0.33, 0.24)), lanterns=((0.86, 0.77, 0.66), (0.60, 0.32, 0.27), (0.55, 0.42, 0.30)),
             chandler=((0.82, 0.79, 0.68), (0.30, 0.42, 0.52), (0.48, 0.38, 0.29)))
DADO, LINING, BOARD = 1.05, 0.02, 0.19      # UNITS: metres
BEAM = (0.16, 0.14)                          # wide, deep


def cuts(tag, z0=0.0):
    """The cutters (kit.cut_block) of a trade's arch, as deep as its room, and of the room."""
    T = spec.TRADES[tag]
    (cu, r, spring, _v), (u0, u1, v0, v1, high) = T["arch"], T["room"]
    room = Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, z0 + 0.02 + high / 2)) @ Matrix.Diagonal((u1 - u0, v1 - v0, high, 1))
    return kit.arch_cuts(cu, 2 * r, z0 + spring, z0 - 0.5, -0.5, v0 + 0.05) + [(room, 0.0)]


def line(b, tag, z0=0.0):
    """Walls, dado, boards, ceiling and beams of a trade's room."""
    T = spec.TRADES[tag]
    wall, dado, floor = (kit.flat(name + tag, colour) for name, colour in zip(("lining_trade_", "indoor_dado_", "indoor_floor_"), LOOKS[T["what"]]))
    (cu, r, _spring, deep), (u0, u1, v0, v1, high) = T["arch"], T["room"]
    t, f, top = LINING, z0 + 0.02, z0 + 0.02 + high
    for mat, out, a, c in ((wall, t, f, top), (dado, t + 0.015, f, f + DADO), (dado, t + 0.035, f + DADO, f + DADO + 0.05)):
        b.box(mat, u0, u0 + out, v0, v1, a, c)
        b.box(mat, u1 - out, u1, v0, v1, a, c)
        b.box(mat, u0, u1, v1 - out, v1, a, c)
    b.box(wall, u0, u1, v0, v1, top - t, top)
    n = round((u1 - u0) / BOARD)
    for k in range(n):
        a, c = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        b.box(floor, a + 0.004, c - 0.004, v0, v1, f - 0.02, f + 0.015)
    b.box(floor, cu - r, cu + r, deep - 0.06, v0, f - 0.02, f + 0.012)
    for k in range(3):
        v = v0 + (v1 - v0) * (k + 0.5) / 3
        b.box(floor, u0, u1, v - BEAM[0] / 2, v + BEAM[0] / 2, top - BEAM[1], top)
