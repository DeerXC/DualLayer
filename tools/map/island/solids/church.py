"""The church's solids (DESIGN 7.2; spec.CHURCH, spec.CHURCH_DOOR, spec.PORCH): the nave's four walls with the door in the east wall that faces the
square, the leaves of that door, the paving of its floor, and the porch before the door (four piers and a flat roof).

parts/houses.py church_shell emits the walls, the leaves and the floor as the nave's collider (its roof is the house's gable, which is not a box), parts/church.py
the porch; art/church/ draws on them. The church is square to the island's axes: x along the nave (the altar west, the door east), y across it.
"""
from .. import spec
from . import Block

C = spec.CHURCH
CX, CY = C["c"]
X0, X1, Y0, Y1 = CX - C["w"] / 2, CX + C["w"] / 2, CY - C["d"] / 2, CY + C["d"] / 2
TH = C["wall"]
DA, DB, DH = spec.CHURCH_DOOR
P = spec.PORCH
PORCH_FOOT = spec.CHURCH_Z                                  # the porch's piers stand on the square's paving


def nave_walls(zbot, pad, eave):
    """The nave's walls, from their foot (houses.wall_foot) to the eave: west (behind the altar), south, north, and the east wall either side of the
    door and over it."""
    return [Block("plaster", "west", X0, X0 + TH, Y0, Y1, zbot, eave),
            Block("plaster", "south", X0 + TH, X1 - TH, Y0, Y0 + TH, zbot, eave),
            Block("plaster", "north", X0 + TH, X1 - TH, Y1 - TH, Y1, zbot, eave),
            Block("plaster", "east_s", X1 - TH, X1, Y0, DA, zbot, eave),
            Block("plaster", "east_n", X1 - TH, X1, DB, Y1, zbot, eave),
            Block("plaster", "over_door", X1 - TH, X1, DA, DB, pad + DH, eave)]


def door_leaves(pad):
    """The two leaves of the door, open into the nave: thin boards square to the wall, each as wide as half the opening, just inside its reveal."""
    leaf, wide = spec.CHURCH_LEAF, 0.5 * (DB - DA)
    near, far = leaf["off"], leaf["off"] + leaf["thick"]
    return [Block("wood", "leaf", X1 - TH - wide, X1 - TH, y0, y1, pad + leaf["low"], pad + DH - leaf["short"]) for y0, y1 in ((DA + near, DA + far), (DB - far, DB - near))]


def nave_floor(pad):
    """The paving of the nave, a thin slab on its floor."""
    return Block("paving", "floor", CX - (C["w"] - 2 * TH) / 2, CX + (C["w"] - 2 * TH) / 2, CY - (C["d"] - 2 * TH) / 2, CY + (C["d"] - 2 * TH) / 2,
                 pad, pad + 0.02)


def porch_piers():
    """The porch's four piers at its corners (the church's wall is its fifth side), from under the paving to the roof's underside."""
    top = P["roof_top"] - P["roof_thick"]
    out = []
    for cx, cy in ((P["x0"] + 0.45, P["y0"] + 0.45), (P["x1"] - 0.45, P["y0"] + 0.45), (P["x0"] + 0.45, P["y1"] - 0.45), (P["x1"] - 0.45, P["y1"] - 0.45)):
        out.append(Block("stone", "pier", cx - P["pier"] / 2, cx + P["pier"] / 2, cy - P["pier"] / 2, cy + P["pier"] / 2, PORCH_FOOT - 0.4, top))
    return out


def porch_roof():
    """The porch's flat roof, from the church's wall (0.2 m into it) to its front."""
    return Block("stone", "porch_roof", P["x0"] - 0.2, P["x1"], P["y0"], P["y1"], P["roof_top"] - P["roof_thick"], P["roof_top"])
