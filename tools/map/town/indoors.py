"""What a room is made of (docs/DESIGN.md 6.12): plaster and wood that look into a room take the roles of indoors, limewash and wood_in, whoever built them. WHY by the place: the
plaster of a house carries runs of rain and bare patches wherever its occlusion map is dark, which outdoors is under a ledge and in a room is every wall: smoke on all of them.
"""
import numpy as np

from island import mesh as M, spec
from island.parts import lighthouse
from island.solids import hall
from island.solids.rooms import Room, entered_rooms
from .materials import hex_colour

ROLE = {M.ROLE_ID["plaster"]: M.ROLE_ID["limewash"], M.ROLE_ID["wood"]: M.ROLE_ID["wood_in"]}

# the rooms with four walls, and the passage under the hall of the market, open at both ends but under a roof
ROOMS = [*entered_rooms(), Room("market passage", hall.CX - hall.AW / 2, hall.Y0, hall.CX + hall.AW / 2, hall.Y1, hall.Z0, 4.8)]
HEIGHTS = np.linspace(0.0, spec.LIGHT["top"], 40)      # over the floor of the lighthouse, whose round wall leans in

SPOTS = np.array([(a, b, 8 - a - b) for a in range(9) for b in range(9 - a)]) / 8.0 * 0.96 + 0.04 / 3.0      # the points of a triangle that are asked, none on its edge


def rooms_walked():
    """Every room a body walks in, for the follow camera (docs/DESIGN.md 3.7, src/scene/Town.h RoomAt): ROOMS, the cellar under the bell stair and the three round rooms of the lighthouse."""
    x0, x1, y0, y1 = spec.BELLSTAIR["room"]
    out = [*ROOMS, Room("cellar", x0, y0, x1, y1, spec.BELLSTAIR["floor"], spec.BELLSTAIR["roof"] - spec.BELLSTAIR["floor"])]
    (x, y), light = spec.LIGHTHOUSE, spec.LIGHT
    low, high = light["room"]
    walls = [lighthouse.radius(foot) - light["wall"] for foot in (0.0, low)] + [spec.LANTERN["r"] - 0.35]      # the lamp room has panes, thinner than the wall that a doorway goes through
    for name, foot, ceiling, r in zip(("lighthouse", "keeper's room", "lamp room"), (0.0, low, light["top"]), (light["ground"], high, light["top"] + 5.0), walls):
        out.append(Room(name, x - r, y - r, x + r, y + r, light["floor"] + foot, ceiling - foot, True))
    return out


def looks_in(tris, normals):
    """Which triangles (n, 3, 3) look into a room: some point just before them lies within its walls and over its floor. WHY not their middle: a wall goes on under the floor and
    over the ceiling, and of its two triangles one stayed as it was."""
    out = np.zeros(len(tris), bool)
    for weights in SPOTS:
        x, y, z = (np.einsum("k,nkd->nd", weights, tris) + normals * spec.INDOORS["before"]).T
        up = z - spec.LIGHT["floor"]
        round_wall = np.interp(up, HEIGHTS, [lighthouse.radius(h) - spec.LIGHT["wall"] for h in HEIGHTS])
        out |= (np.hypot(x - spec.LIGHTHOUSE[0], y - spec.LIGHTHOUSE[1]) < round_wall) & (up > 0.0)
        for r in ROOMS:
            out |= (x > r.x0) & (x < r.x1) & (y > r.y0) & (y < r.y1) & (z > r.floor) & (z < r.floor + spec.INDOORS["high"])
    return out


def washed(colour):
    """The colour of a wall under the pale wash of the rooms: its own, moved a part of the way to the wash."""
    part = spec.INDOORS["part"]
    return (1.0 - part) * np.asarray(colour, float) + part * np.asarray(hex_colour(spec.INDOORS["wash"]))


def of_meshes(meshes):
    """Meshes of art (art.ArtMesh) with what looks into a room as meshes of their own."""
    out = []
    for m in meshes:
        role = ROLE.get(m.role)
        if role is None:
            out.append(m)
            continue
        tris = m.positions[m.indices]
        within = looks_in(tris, m.normals[m.indices].mean(axis=1))
        if not within.any():
            out.append(m)
            continue
        if not within.all():
            out.append(m._replace(indices=m.indices[~within]))
        out.append(m._replace(indices=m.indices[within], role=role, albedo=tuple(washed(m.albedo)) if role == M.ROLE_ID["limewash"] else m.albedo))
    return out


def of_triangles(tris, roles, colours):
    """(roles, colours) of the triangles drawn by the generators, those in a room with the roles of indoors."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    roles, colours = np.array(roles), np.array(colours, float)
    within = looks_in(tris, n)
    for was, role in ROLE.items():
        on = within & (roles == was)
        if role == M.ROLE_ID["limewash"]:
            colours[on] = washed(colours[on])
        roles[on] = role
    return roles, colours
