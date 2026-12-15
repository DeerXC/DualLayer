"""The harbour office's solids (DESIGN 8.1, T2; spec.OFFICE): the walls with their two doors, the stone landing 4.0 m over the quay on its corbels, the
stair of A hung on the front with its rail, gate and screen, the floors, the desk, the furniture of the two rooms and their lamps, what fills the doors in each
moment, the hood and the roof.

parts/q1.py office emits them as the office's colliders; art/harbour/office.py draws on them. The front is the south wall, its outer face on y0, the
back edge of the quay; "out" is toward the sea (-y).
"""
import math

from .. import spec
from . import Block, parts

O = spec.OFFICE
QUAY_Z = spec.QUAY_Z
WALL = O["wall"]
SILL_Z = QUAY_Z + O["sill"]             # the sill of the upper door and the floor of the upper room
FRONT = parts.Face("south", O["y0"])     # the front, the south wall's outer face


def stair_treads():
    """The treads of the stair (A): (x from, x to, top z), from the foot to the landing, each rising sill / n."""
    return parts.treads(O["stair"], O["landing"]["x"][0], O["sill"], QUAY_Z)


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
    return parts.stone_landing(FRONT, O["landing"], SILL_Z)


def stair_solids(moment):
    """A: the treads, each resting on the one below. B: none (its stubs are only drawn)."""
    return parts.hung_stair(FRONT, O["stair"], O["landing"]["x"][0], O["sill"], QUAY_Z, moment)


def rail(moment):
    """A: the rail along the open side of the stair and of the landing, the gate shut at the foot and its screen along the first treads."""
    st, la, lb = O["stair"], *O["landing"]["x"]
    out, lo = st["out"], O["landing"]["out"]
    T = stair_treads()
    spans = [("u", a, b, -out, top) for a, b, top in T]
    spans += [("u", la, lb, -lo, SILL_Z), ("v", la, -lo, -out, SILL_Z)]
    g = O["gate"]
    return (parts.railing(FRONT, O["rail"], spans, moment)
            + parts.iron_gate(FRONT, g, O["rail"]["thick"], st["foot"], out, QUAY_Z, T[g["screen"] - 1][1], moment))


def floors():
    """The floor of the upper room, `slab` thick under the sill; the floor of the ground floor, 2 cm on the quay; the desk."""
    x0, x1, y0 = O["x0"], O["x1"], O["y0"]
    y1 = y0 + O["depth"]
    k0, k1, a, b = O["desk"]
    return [Block("wood", "upper floor", x0 + WALL, x1 - WALL, y0 + WALL, y1 - WALL, SILL_Z - O["slab"], SILL_Z),
            Block("wood", "ground floor", x0 + WALL, x1 - WALL, y0 + WALL, y1 - WALL, QUAY_Z, QUAY_Z + 0.02),
            Block("wood", "desk", k0, k1, y0 + a, y0 + b, QUAY_Z, QUAY_Z + O["desk_h"])]


def rooms():
    """What stops the body in the two rooms (both moments; spec.OFFICE ground_room, upper_room): the stove, the tall shelf, the bench and the cupboard of the ground floor; the
    chart table, the press, the chests, the two racks and the chest of drawers of the upper room. Each (x from, to; depth from the front, from, to; top over its room's floor)."""
    y0 = O["y0"]
    out = []
    for room, floor, what in (("ground_room", QUAY_Z, ("stove", "shelf", "bench", "cupboard")), ("upper_room", SILL_Z, ("table", "press", "chests", "ledgers", "charts", "drawers"))):
        for name in what:
            a, b, v0, v1, top = O[room][name]
            out.append(Block("iron" if name == "stove" else "wood", name, a, b, y0 + v0, y0 + v1, floor, floor + top))
    return out


def room_lamp(room):
    """The warm lamp of a room (spec.OFFICE `room`['lamp']): (x, y, z) of its flame."""
    x, v, h = O[room]["lamp"]
    return x, O["y0"] + v, (QUAY_Z if room == "ground_room" else SILL_Z) + h


def doors(moment):
    """A: the upper door barred, its hole filled. B: the door and a beam fallen across the ground door, 0.3 m out from the wall to 0.3 m in."""
    y0 = O["y0"]
    if moment == "A":
        u0, u1 = O["upper"]
        return [Block("wood", "barred", u0, u1, y0, y0 + WALL, SILL_Z, SILL_Z + O["upper_h"])]
    d0, d1 = O["door"]
    return [Block("wood", "fallen door", d0 + 0.05, d1 - 0.05, y0 - 0.4, y0 + 0.2, QUAY_Z, QUAY_Z + O["door_h"])]


def hood():
    """The hood over the upper door (both moments): (centre, size, pitch in radians) of its tilted slab."""
    return parts.tiled_hood(FRONT, O["hood"], SILL_Z)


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
