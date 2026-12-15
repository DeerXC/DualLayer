"""The lock keeper's hut's solids (DESIGN 8.1, P3; spec.HUT): the four walls with the door in the east one, the floor of the room 0.6 m over the quay, the
two steps up to the door, his bed and his stove, and the hip roof.

parts/q1.py hut emits them as the hut's colliders; art/harbour/hut.py draws on them. The hut is square to the island's axes: u runs east from its middle,
v north from the outer face of its south wall (the wall toward the sea gate); heights in spec.HUT are over its floor.
"""
from .. import spec
from . import Block

H = spec.HUT
QUAY_Z = spec.QUAY_Z
FLOOR = H["floor"]
EAVE = FLOOR + H["wall_h"]
HALF = H["w"] / 2
WALL = H["wall"]


def x(u):
    """The island's x of a u of the hut's frame."""
    return H["c"][0] + u


def y(v):
    """The island's y of a v of the hut's frame."""
    return H["c"][1] - H["d"] / 2 + v


def hut_box(role, what, u0, u1, v0, v1, z0, z1):
    """A block given in the hut's frame."""
    return Block(role, what, x(u0), x(u1), y(v0), y(v1), z0, z1)


def hut_walls():
    """The four walls, `wall` thick, from 0.3 m under the quay to the eave; the east wall cut by the door (the windows are only drawn: glass stops the
    body as the wall would)."""
    d, zb = H["d"], QUAY_Z - 0.3
    d0, d1 = H["door"]
    top = FLOOR + H["door_h"]
    e = HALF - WALL
    return [hut_box("plaster", "south", -HALF, HALF, 0.0, WALL, zb, EAVE),
            hut_box("plaster", "north", -HALF, HALF, d - WALL, d, zb, EAVE),
            hut_box("plaster", "west", -HALF, -e, WALL, d - WALL, zb, EAVE),
            hut_box("plaster", "east", e, HALF, WALL, d0, zb, EAVE),
            hut_box("plaster", "under door", e, HALF, d0, d1, zb, FLOOR),
            hut_box("plaster", "over door", e, HALF, d0, d1, top, EAVE),
            hut_box("plaster", "east", e, HALF, d1, d - WALL, zb, EAVE)]


def hut_floor():
    """The floor of the room, inside the walls, filled down to 0.3 m under the quay."""
    e = HALF - WALL
    return hut_box("wood", "floor", -e, e, WALL, H["d"] - WALL, QUAY_Z - 0.3, FLOOR)


def steps():
    """The two steps up to the door: one block `out` deep in front of it, a hand wider on each side, its top one `rise` under the floor (the quay is
    the step under it)."""
    s = H["step"]
    d0, d1 = H["door"]
    return [hut_box("stone", "step", HALF, HALF + s["out"], d0 - s["pad"], d1 + s["pad"], QUAY_Z - 0.3, FLOOR - s["rise"])]


def furniture():
    """What stands in the room and stops the body: his bed and his cupboard along the west wall, the stove in the north-east corner, his chest under a south window (the table is a prop)."""
    out = []
    for what in ("bed", "stove", "cupboard", "chest"):
        u0, u1, v0, v1, top = H[what]
        out.append(hut_box("iron" if what == "stove" else "wood", what, u0, u1, v0, v1, FLOOR, FLOOR + top))
    return out


def hut_roof():
    """The hip roof: its south and north slopes (quads from the eave's corners up to the ridge) and its east and west ends (triangles up to the ridge's
    ends), each counter-clockwise from above, so that its front faces up and out."""
    o, r = H["eave"], H["ridge"]
    d = H["d"]
    c = [(x(-HALF - o), y(-o)), (x(HALF + o), y(-o)), (x(HALF + o), y(d + o)), (x(-HALF - o), y(d + o))]   # south-west, south-east, north-east, north-west
    top = EAVE + H["rise"]
    rw, re = (x(-r), y(d / 2), top), (x(r), y(d / 2), top)
    sw, se, ne, nw = ((p[0], p[1], EAVE) for p in c)
    slopes = [(sw, se, re, rw), (ne, nw, rw, re)]
    ends = [(se, ne, re), (nw, sw, rw)]
    return slopes, ends


def hut_windows():
    """Each window as (wall, middle along the wall's frame (u for the south wall, v for the east), width, sill z, top z)."""
    return [(wall, m, w, FLOOR + H["sill"], FLOOR + H["win_top"]) for wall in ("south", "east") for (m, w) in H["windows"][wall]]


def lamp():
    """The middle of the lamp over the door (x, y, z): where the light of B stands and the art hangs the lantern."""
    v, out, z = H["lamp"]
    return x(HALF + out), y(v), FLOOR + z


def top():
    """The highest point of the hut, its ridge (the plan's sight lines count the hut to here)."""
    return EAVE + H["rise"]
