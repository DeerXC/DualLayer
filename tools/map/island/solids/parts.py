"""The parts library of the hand-made buildings (docs/SLICE.md, "One shape, two users"): the pieces that recur on their fronts, each turned from its numbers
in spec (one dict a part, its `age` what twelve years did to it in B) into the blocks that are walked on or stop the body. The look script draws the same
part on the same blocks with the same numbers (art/harbour/parts.py), so a new building is mostly a list of parts.

A part is placed on a face: a wall's outer plane, given by the side it looks to and where that plane is. On a face, u runs along the wall (left to right
seen from outside), v into the wall (out of it negative) and z over the sea; `block` turns that frame into the island's axes. Only the four sides of the
compass: a wall turned off them needs a block with a yaw.
"""
import math
from collections import namedtuple

from . import Block

# A wall's outer face: `side` the way it looks ("south": out toward -y), `at` the face's place across it (y for south and north, x for east and west).
Face = namedtuple("Face", "side at")


def block(face, role, what, u0, u1, v0, v1, z0, z1):
    """A block given in the face's frame, in the island's axes."""
    if face.side == "south":
        return Block(role, what, u0, u1, face.at + v0, face.at + v1, z0, z1)
    if face.side == "north":
        return Block(role, what, -u1, -u0, face.at - v1, face.at - v0, z0, z1)
    if face.side == "east":
        return Block(role, what, face.at - v1, face.at - v0, u0, u1, z0, z1)
    if face.side == "west":
        return Block(role, what, face.at + v0, face.at + v1, -u1, -u0, z0, z1)
    raise ValueError("a face looks to the four sides of the compass, not %r" % (face.side,))


def standing(part, moment):
    """Whether the part stands in the moment: in B not when its age says it has fallen."""
    return moment == "A" or part.get("age", {}).get("b") != "fallen"


def treads(stair, to_u, height, base_z):
    """The treads of a stair along a wall from its foot (stair["foot"]) to `to_u`, rising `height` from `base_z`: (u from, u to, top z), each rising
    height / n."""
    n, foot = stair["n"], stair["foot"]
    run, rise = (to_u - foot) / n, height / n
    return [(foot + k * run, foot + (k + 1) * run, base_z + rise * (k + 1)) for k in range(n)]


def hung_stair(face, part, to_u, height, base_z, moment):
    """A stair hung on the wall: each tread a block resting on the one below, coming `out` from the face. None in a moment it has fallen in (its stubs
    in B are only drawn)."""
    if not standing(part, moment):
        return []
    return [block(face, "stone", "tread", a, b, -part["out"], 0.0, top - part["t"], top) for a, b, top in treads(part, to_u, height, base_z)]


def corbel_us(landing):
    """The u of the middle of the two corbels under a landing."""
    la, lb = landing["x"]
    inset = landing["corbel"]["inset"]
    return (la + inset, lb - inset)


def stone_landing(face, part, top_z):
    """A stone landing on the face, its top at `top_z` (both moments: stone lasts), and its two corbels under it."""
    la, lb = part["x"]
    lo, lt, c = part["out"], part["t"], part["corbel"]
    out = [block(face, "stone", "landing", la, lb, -lo, 0.0, top_z - lt, top_z)]
    for uc in corbel_us(part):
        out.append(block(face, "stone", "corbel", uc - c["half"], uc + c["half"], -c["out"], 0.0, top_z - lt - c["tall"], top_z - lt))
    return out


def railing(face, part, spans, moment):
    """A railing as solids: each span a thin wall `h` high, ("u", u0, u1, v, z) along the face or ("v", u, v0, v1, z) out from it, `thick` deep toward
    the face or toward +u, from z up."""
    if not standing(part, moment):
        return []
    h, t = part["h"], part["thick"]
    out = []
    for kind, a, b, c, z in spans:
        if kind == "u":
            out.append(block(face, "iron", "rail", a, b, c, c + t, z, z + h))
        else:
            out.append(block(face, "iron", "rail", a, a + t, b, c, z, z + h))
    return out


def iron_gate(face, part, thick, at_u, out, base_z, screen_to, moment):
    """A gate across the foot of a stair, at `at_u` from the face to `out` from it, `thick` deep away from the stair; and a screen as high along the
    stair's open side to `screen_to`, so that the stair is not climbed past it."""
    if not standing(part, moment):
        return []
    top = base_z + part["h"]
    return [block(face, "iron", "gate", at_u - thick, at_u, -out, 0.0, base_z, top),
            block(face, "iron", "screen", at_u, screen_to, -out, -out + thick, base_z, top)]


def tiled_hood(face, part, sill_z):
    """A hood over a door: (centre, size, pitch in radians) of a slab `t` thick tilted down away from the wall, its top edge on the wall `z` over
    `sill_z`, reaching `out` from it (a face of the south only: the slab is tilted, not a block)."""
    if face.side != "south":
        raise ValueError("a hood is tilted toward -y: a face of the south")
    ha, hb = part["x"]
    hp, ho, ht = math.radians(part["pitch"]), part["out"], part["t"]
    centre = (0.5 * (ha + hb), face.at - 0.5 * ho, sill_z + part["z"] - 0.5 * ho * math.tan(hp) - 0.5 * ht)
    return centre, (hb - ha, ho / math.cos(hp), ht), hp
