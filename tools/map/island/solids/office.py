"""The harbour office's solids (DESIGN 8.1, T2; spec.OFFICE): the walls with their two doors, the stone landing 4.0 m over the quay on its corbels, the
stair of A hung on the front with its rail, gate and screen, the floors, the desk, what fills the doors in each moment, the hood and the roof.

parts/q1.py office emits them as the office's colliders; art/harbour/office.py draws on them. The front is the south wall, its outer face on y0, the
back edge of the quay; "out" is toward the sea (-y).
"""
import math

from .. import spec
from . import Block

O = spec.OFFICE
QUAY_Z = spec.QUAY_Z
WALL = O["wall"]
SILL_Z = QUAY_Z + O["sill"]             # the sill of the upper door and the floor of the upper room
RAIL = 0.05                             # the thickness of the rail's solid


def stair_treads():
    """The treads of the stair (A): (x from, x to, top z), from the foot to the landing, each rising sill / n."""
    n, foot, land = O["stair_n"], O["stair_foot"], O["landing"][0]
    run, rise = (land - foot) / n, O["sill"] / n
    return [(foot + k * run, foot + (k + 1) * run, QUAY_Z + rise * (k + 1)) for k in range(n)]


def corbels():
    """The x of the middle of the two corbels under the landing."""
    la, lb = O["landing"]
    return (la + 0.35, lb - 0.35)


def walls():
    """The four walls, 0.4 m thick, from 0.3 m under the quay to the eave; the front cut by the ground door and the upper door."""
    x0, x1, y0 = O["x0"], O["x1"], O["y0"]
    y1 = y0 + O["depth"]
    zb, eave = QUAY_Z - 0.3, QUAY_Z + O["height"]
    d0, d1 = O["door"]
    u0, u1 = O["upper"]
    door_top, up_top = QUAY_Z + O["door_h"], SILL_Z + O["upper_h"]
    s = (y0, y0 + WALL)
    return [Block("plaster", "south", x0, d0, *s, zb, eave),
            Block("plaster", "over door", d0, d1, *s, door_top, eave),
            Block("plaster", "south", d1, u0, *s, zb, eave),
            Block("plaster", "under upper", u0, u1, *s, zb, SILL_Z),
            Block("plaster", "over upper", u0, u1, *s, up_top, eave),
            Block("plaster", "south", u1, x1, *s, zb, eave),
            Block("plaster", "north", x0, x1, y1 - WALL, y1, zb, eave),
            Block("plaster", "west", x0, x0 + WALL, y0 + WALL, y1 - WALL, zb, eave),
            Block("plaster", "east", x1 - WALL, x1, y0 + WALL, y1 - WALL, zb, eave)]


def landing():
    """The landing (both moments), whose outer edge is the grip (q1.grips), and its two corbels."""
    la, lb = O["landing"]
    y0, lo, lt = O["y0"], O["landing_out"], O["landing_t"]
    out = [Block("stone", "landing", la, lb, y0 - lo, y0, SILL_Z - lt, SILL_Z)]
    for xc in corbels():
        out.append(Block("stone", "corbel", xc - 0.2, xc + 0.2, y0 - 0.5, y0, SILL_Z - lt - 0.9, SILL_Z - lt))
    return out


def stair_solids(moment):
    """A: the treads, each resting on the one below. B: none (its stubs are only drawn)."""
    if moment != "A":
        return []
    y0 = O["y0"]
    return [Block("stone", "tread", a, b, y0 - O["stair_out"], y0, top - O["tread_t"], top) for a, b, top in stair_treads()]


def rail(moment):
    """A: the rail along the open side of the stair and of the landing, the gate shut at the foot and its screen along the first treads."""
    if moment != "A":
        return []
    y0, out, rh = O["y0"], O["stair_out"], O["rail_h"]
    la, lb = O["landing"]
    lo = O["landing_out"]
    foot, gate = O["stair_foot"], QUAY_Z + O["gate_h"]
    T = stair_treads()
    blocks = [Block("iron", "rail", a, b, y0 - out, y0 - out + RAIL, top, top + rh) for a, b, top in T]
    blocks += [Block("iron", "rail", la, lb, y0 - lo, y0 - lo + RAIL, SILL_Z, SILL_Z + rh),
               Block("iron", "rail", la, la + RAIL, y0 - lo, y0 - out, SILL_Z, SILL_Z + rh),
               Block("iron", "gate", foot - RAIL, foot, y0 - out, y0, QUAY_Z, gate),
               Block("iron", "screen", foot, T[O["screen"] - 1][1], y0 - out, y0 - out + RAIL, QUAY_Z, gate)]
    return blocks


def floors():
    """The floor of the upper room, `slab` thick under the sill; the floor of the ground floor, 2 cm on the quay; the desk."""
    x0, x1, y0 = O["x0"], O["x1"], O["y0"]
    y1 = y0 + O["depth"]
    k0, k1, a, b = O["desk"]
    return [Block("wood", "upper floor", x0 + WALL, x1 - WALL, y0 + WALL, y1 - WALL, SILL_Z - O["slab"], SILL_Z),
            Block("wood", "ground floor", x0 + WALL, x1 - WALL, y0 + WALL, y1 - WALL, QUAY_Z, QUAY_Z + 0.02),
            Block("wood", "desk", k0, k1, y0 + a, y0 + b, QUAY_Z, QUAY_Z + O["desk_h"])]


def doors(moment):
    """A: the upper door barred, its hole filled. B: the door and a beam fallen across the ground door, 0.3 m out from the wall to 0.3 m in."""
    y0 = O["y0"]
    if moment == "A":
        u0, u1 = O["upper"]
        return [Block("wood", "barred", u0, u1, y0, y0 + WALL, SILL_Z, SILL_Z + O["upper_h"])]
    d0, d1 = O["door"]
    return [Block("wood", "fallen door", d0 + 0.05, d1 - 0.05, y0 - 0.4, y0 + 0.2, QUAY_Z, QUAY_Z + O["door_h"])]


def hood():
    """The hood over the upper door (both moments): (centre, size, pitch in radians) of a slab 0.12 m thick tilted down to the sea, its top edge on the
    wall `hood_z` over the sill, reaching `hood_out` from the wall."""
    ha, hb = O["hood"]
    hp, ho, ht = math.radians(O["hood_pitch"]), O["hood_out"], 0.12
    centre = (0.5 * (ha + hb), O["y0"] - 0.5 * ho, SILL_Z + O["hood_z"] - 0.5 * ho * math.tan(hp) - 0.5 * ht)
    return centre, (hb - ha, ho / math.cos(hp), ht), hp


def roof():
    """The roof's two slopes (quads, counter-clockwise from above) and its two gables (triangles over the east and west walls)."""
    x0, x1, y0, d = O["x0"], O["x1"], O["y0"], O["depth"]
    y1 = y0 + d
    eave = QUAY_Z + O["height"]
    pitch, ov = math.radians(O["pitch"]), O["eave_out"]
    hh = (0.5 * d + ov) * math.tan(pitch)
    ym = 0.5 * (y0 + y1)
    slopes = [((x0 - ov, y0 - ov, eave), (x1 + ov, y0 - ov, eave), (x1 + ov, ym, eave + hh), (x0 - ov, ym, eave + hh)),
              ((x1 + ov, y1 + ov, eave), (x0 - ov, y1 + ov, eave), (x0 - ov, ym, eave + hh), (x1 + ov, ym, eave + hh))]
    gables = [((xx, y0, eave), (xx, y1, eave), (xx, ym, eave + 0.5 * d * math.tan(pitch))) for xx in (x0, x1)]
    return slopes, gables
