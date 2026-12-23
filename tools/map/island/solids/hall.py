"""The market hall's solids (DESIGN 7.8, 7.12, 8.10; spec.HALL, spec.HALL_UPPER): the arcade's two piers and the lintel over its arch, the shut door at
the back of the passage, the walls of the upper hall with the door to the hall lane, the loggia's parapet (a ledge of 0.95 m), its columns and the
architrave, and the fair committee's furniture of the upper hall.

parts/landmarks.py market_hall emits them as the hall's collider (with its roof, turret and stair, which are not boxes); art/market/hall.py draws on
them. The hall is square to the island's axes: x along its front, y into it, z over the sea.
"""
from .. import spec
from . import Block

H = spec.HALL
U = spec.HALL_UPPER
CX, CY = H["c"]
W, D = H["w"], H["d"]
X0, X1, Y0, Y1 = CX - W / 2, CX + W / 2, CY - D / 2, CY + D / 2
SQ = spec.SQUARE_Z
Z0 = SQ - 0.4                       # the foot of the arcade, under the square's paving
FLOOR = U["floor"]
TOP = FLOOR + U["wall"]
AW, AH = H["arch"]
PASSAGE_END = 0.85                  # UNITS: metres: the passage's shut door stands this far before the back of the building: the bank behind it reaches in under the wall


def arcade():
    """The two piers of the arcade, from the side walls to the arch, and the lintel over the arch: the storey under the upper floor."""
    return [Block("plaster", "west pier", X0, CX - AW / 2, Y0, Y1, Z0, FLOOR),
            Block("plaster", "east pier", CX + AW / 2, X1, Y0, Y1, Z0, FLOOR),
            Block("plaster", "lintel", CX - AW / 2, CX + AW / 2, Y0, Y1, SQ + AH, FLOOR)]


def upper_walls():
    """The back wall of the upper hall with its door to the hall lane (the part over the door down to 2.3 m over the floor), and its side walls."""
    d0, d1 = U["door"]
    return [Block("plaster", "back west", X0, d0, Y1 - 0.4, Y1, FLOOR, TOP),
            Block("plaster", "back east", d1, X1, Y1 - 0.4, Y1, FLOOR, TOP),
            Block("plaster", "over door", d0, d1, Y1 - 0.4, Y1, FLOOR + 2.3, TOP),
            Block("plaster", "west wall", X0, X0 + 0.4, Y0, Y1, FLOOR, TOP),
            Block("plaster", "east wall", X1 - 0.4, X1, Y0, Y1, FLOOR, TOP)]


def column_xs():
    """The x of the middle of each of the loggia's five columns (the tie beams run from them to the back wall)."""
    return [X0 + 1.5 + k * (W - 3.0) / 4 for k in range(5)]


def loggia():
    """The parapet of the loggia (a ledge), its five columns and the architrave over them."""
    out = [Block("stone", "parapet", X0, X1, Y0, Y0 + 0.3, FLOOR, FLOOR + 0.95)]
    out += [Block("stone", "column", x - 0.25, x + 0.25, Y0 - 0.05, Y0 + 0.45, FLOOR, TOP) for x in column_xs()]
    out.append(Block("stone", "architrave", X0, X1, Y0 - 0.05, Y0 + 0.45, TOP - 0.3, TOP))
    return out


def passage_door():
    """The door at the back of the passage under the arch, shut: the passage is a dead end."""
    return Block("wood", "passage door", CX - AW / 2, CX + AW / 2, Y1 - PASSAGE_END, Y1, SQ, SQ + AH)


def committee_furniture(moment):
    """What stands in the upper hall and stops the body, each (u0, u1, v0, v1, top) of spec.HALL_UPPER `furniture` in the hall's frame (u from its
    middle along the front, v in from its front, top over the floor): the committee's cupboard of ledgers, the trestle of the fair's bunting, the
    bench along the back wall, the press on the west end wall, two forms in rows and the stack of spare forms. The trestle is the fair's, in A only; B keeps the cupboard and the bench under the roof."""
    out = []
    for what, (u0, u1, v0, v1, top) in U["furniture"].items():
        if what == "trestle" and moment == "B":
            continue
        out.append(Block("wood", what, CX + u0, CX + u1, Y0 + v0, Y0 + v1, FLOOR, FLOOR + top))
    return out
