"""The keeper's cottage's solids (DESIGN 8.5, Q4; spec.COTTAGE, spec.COTTAGE_PAD): its footing, the four walls with the door in the north one (from the
keeper's path), the floor, the child's bed and desk, the two tie beams, the roof of each moment and the two windows of the south wall.

parts/q4.py cottage emits them as the cottage's collider; art/summit/cottage.py draws on them. The cottage is square to the island's axes: u runs east
from its middle, v north from the outer face of its south wall; heights are over the sea.

B, twelve years on: the south slope of the roof has come down and the north one leans on the north wall, so the south half of the room is under the sky.
"""
from .. import spec
from . import Block

C = spec.COTTAGE
FLOOR = spec.COTTAGE_PAD
EAVE = FLOOR + C["wall"]
HALF = C["w"] / 2
D = C["d"]
WALL = C["thick"]


def cottage_x(u):
    """The island's x of a u of the cottage's frame."""
    return C["c"][0] + u


def cottage_y(v):
    """The island's y of a v of the cottage's frame."""
    return C["c"][1] - D / 2 + v


def cottage_box(role, what, u0, u1, v0, v1, z0, z1):
    """A block given in the cottage's frame."""
    return Block(role, what, cottage_x(u0), cottage_x(u1), cottage_y(v0), cottage_y(v1), z0, z1)


def cottage_walls():
    """The footing under the whole house, and the four walls to the eave, the north one cut by the door."""
    d0, d1 = C["door"]
    e = HALF - WALL
    return [cottage_box("plaster", "footing", -HALF, HALF, 0.0, D, FLOOR - C["footing"], FLOOR),
            cottage_box("plaster", "south", -HALF, HALF, 0.0, WALL, FLOOR, EAVE),
            cottage_box("plaster", "west", -HALF, -e, WALL, D - WALL, FLOOR, EAVE),
            cottage_box("plaster", "east", e, HALF, WALL, D - WALL, FLOOR, EAVE),
            cottage_box("plaster", "north", -HALF, d0, D - WALL, D, FLOOR, EAVE),
            cottage_box("plaster", "north", d1, HALF, D - WALL, D, FLOOR, EAVE),
            cottage_box("plaster", "over door", d0, d1, D - WALL, D, FLOOR + C["door_h"], EAVE)]


def child_furniture(moment):
    """What stands in the room and stops the body (spec.COTTAGE, each u0, u1, v0, v1, top over the floor): the child's iron bed along the west wall,
    and in A the wooden desk under the south wall's east window, a wardrobe in the north-east corner and a shelf on the west wall. In B both stand under the sky (DESIGN 3.9): the iron bed rusts and stands, the raw desk
    has rotted to stubs. The supper table of the finds is a prop."""
    out = []
    for what in ("bed", "desk", "wardrobe", "shelf") if moment == "A" else ("bed",):
        u0, u1, v0, v1, top = C[what]
        out.append(cottage_box("wood", what, u0, u1, v0, v1, FLOOR, FLOOR + top))
    return out


def ties():
    """The two tie beams across the room from wall top to wall top, each (v of its middle); spec.TIE square."""
    return list(C["ties"])


def cottage_roof(moment):
    """The roof as quads (each four points, x, y, z), counter-clockwise from above. A: a gable, its ridge along u over the middle, `rise` over the eave,
    `over` out all round. B: the south slope gone, the north one fallen at its foot onto the north wall's top, leaning from there up to the ridge."""
    o, r = C["over"], C["rise"]
    a, c = cottage_x(-HALF - o), cottage_x(HALF + o)
    ys, ym, yn = cottage_y(-o), cottage_y(D / 2), cottage_y(D + o)
    if moment == "A":
        return [((a, ys, EAVE), (c, ys, EAVE), (c, ym, EAVE + r), (a, ym, EAVE + r)),
                ((c, yn, EAVE), (a, yn, EAVE), (a, ym, EAVE + r), (c, ym, EAVE + r))]
    return [((c, yn, EAVE + C["fallen"]), (a, yn, EAVE + C["fallen"]), (a, ym, EAVE + r), (c, ym, EAVE + r))]


def cottage_windows():
    """The two windows of the south wall toward the sea: each (u of its middle, width, sill z, top z)."""
    return [(u, C["win_w"], FLOOR + C["sill"], FLOOR + C["win_top"]) for u in C["windows"]]


def chalk_board():
    """The child's slate on the south wall, the chalk map (finds 'chalk map'): u0, u1, sill z, top z, on the wall's inner face."""
    u0, u1, z0, z1 = C["slate"]
    return u0, u1, FLOOR + z0, FLOOR + z1
