"""The bell tower's walls (DESIGN 8.4, 7.6; spec.BELL_TOWER, spec.TOWER): hollow, a door on the south face, the walls whole up to the belfry, and
in the belfry piers at the corners and between two openings on each face, the wall over them and the ceiling under the spire.

parts/tower.py tower_shell emits them as the tower's collider (its stair, belfry floor and bell are slabs and solids of parts/tower.py), and
art/church/tower.py draws on them. The tower is square to the island's axes.
"""
from .. import spec
from . import Block

T = spec.TOWER
CX, CY = spec.BELL_TOWER
W, TH = T["w"], T["wall"]
XA, XB, YA, YB = CX - W / 2, CX + W / 2, CY - W / 2, CY + W / 2
OPEN0, OPEN1 = T["belfry"]
D0, D1 = T["door"]
ZD = spec.CHURCH_Z + T["door_h"]
PIERS = ((-W / 2, -W / 2 + 1.0), (-0.3, 0.3), (W / 2 - 1.0, W / 2))     # the belfry's piers on each face (u along the face from its middle)


def tower_walls(zbot, eave):
    """The tower's walls from their foot (houses.wall_foot) to the eave, as the generator lays them (a piece thinner than 2 cm is left out)."""
    out = []

    def seg(what, x0, x1, y0, y1, z0, z1):
        if x1 - x0 > 0.02 and y1 - y0 > 0.02 and z1 - z0 > 0.02:
            out.append(Block("plaster", what, x0, x1, y0, y1, z0, z1))
    seg("south", XA, D0, YA, YA + TH, zbot, OPEN0); seg("south", D1, XB, YA, YA + TH, zbot, OPEN0); seg("over_door", D0, D1, YA, YA + TH, ZD, OPEN0)
    seg("north", XA, XB, YB - TH, YB, zbot, OPEN0)
    seg("west", XA, XA + TH, YA + TH, YB - TH, zbot, OPEN0); seg("east", XB - TH, XB, YA + TH, YB - TH, zbot, OPEN0)
    for (u0, u1) in PIERS:
        seg("pier", CX + u0, CX + u1, YA, YA + TH, OPEN0, OPEN1); seg("pier", CX + u0, CX + u1, YB - TH, YB, OPEN0, OPEN1)
        seg("pier", XA, XA + TH, CY + u0, CY + u1, OPEN0, OPEN1); seg("pier", XB - TH, XB, CY + u0, CY + u1, OPEN0, OPEN1)
    seg("head", XA, XB, YA, YA + TH, OPEN1, eave); seg("head", XA, XB, YB - TH, YB, OPEN1, eave)
    seg("head", XA, XA + TH, YA + TH, YB - TH, OPEN1, eave); seg("head", XB - TH, XB, YA + TH, YB - TH, OPEN1, eave)
    seg("ceiling", XA + TH, XB - TH, YA + TH, YB - TH, eave - 0.45, eave)
    return out
