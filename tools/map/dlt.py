"""dlt.py - the file of the town that the game loads (data/town.dlt, version 43): a writer, and a reader that holds a file to every rule of src/scene/Town.h `TownData::Parse`.

The format is the one of `src/scene/Town.h`. This module has no other dependency than NumPy, so the map tool can write a town for the game (`dlmap build`, `dlmap play`) without
the game. A file that `read` accepts is a file that the game's parser accepts: the checks are the same
(the magic and the version, the counts under their limits, a polygon of 3 to 255 vertices on a material that exists, a mask of prop states of POLYGON_MASKS, the plan as large as its size says, no byte
after the end), and `tests/test_town.cpp` reads the real file the same way.

The town holds one island in four prop states (docs/DESIGN.md 12.1): a mask of four bits, EVENING 1, STORM 2, NOON 4, FESTIVAL 8 (src/scene/SceneData.h). The map
tool writes ALL_STATES in every polygon, street, lamp, and art mesh but the ferry's polygons (NOON or FESTIVAL) and those of the two nights; a box of a thing keeps its own, a box of A in INTACT (noon, evening, festival), of B in
STORM. Version 31: a polygon that depends on whether the aerial was mended has NIGHT_MENDED 16 or NIGHT_BROKEN 32 in the place of STORM: it is in the storm
state of that night only (the boats of the harbour, the wreck: town/__init__.py of_the_night). Two bits over these say how the sail of the festival's stage stands for a polygon that depends on it (SAIL_HALF ..). Polygons have these four bits, and since version 37 the art meshes
but the windows (the leaf of the sea gate).

Little-endian, every number a float32 unless said otherwise:

    magic (8 bytes) "DLTOWN" 0 0, version (u32)
    sea level, spawn x, y, z, yaw, pitch; the moment of the start (u8: 0 A, 1 B)
    materials (u32): name (u8 length, bytes), colour in A (3), in B (3), shines in A (u8), in B (u8)
    places (u32): name, x, y, z
    streets (u32): name, kind (u8: bits 0-1 the shape, 0 street, 1 stair, 2 lane; bits 2-5 the prop states the way is open in), width, point count (u16), the points (x, y, z)
    polygons (u32): prop states (u8), kind (u8: 0 solid, 1 terrain, 2 overlay, 3 water, 4 collider: solid, never drawn, 5 footing (version 33): a tread of a stair, where a foot stands: neither drawn nor solid, 6 shell (version 35): a triangle of a boat, drawn
        from its outer side alone, the one from which it runs clockwise, and lit round), material (u16), vertex count (u8), the vertices
    things (u32): name, verb (u8: 0 open, 1 push, 2 take, 3 give, 4 read), item (name), after (name: a thing, there once that one is open; with a ! before it, while it is shut), text (name), label (name: what the
        prompt calls it), handle (3), box count (u16), the boxes: state (u8),
        prop states (u8), material (u16), centre (3), half size (3), yaw, part count (u8, at most 32), the parts of its look (none: the box itself is drawn): shape (u8: 0 cube,
        1 sphere, 2 cylinder, from 3 on a mesh of data/close.dlc, island/parts/pieces.py), the place in the frame of the box (3: along its x, up, along its z), size (3), yaw, tilt, colour sRGB (3), glow
    lamps (u32): x, y, z, range, colour (3), intensity, flicker, prop states (u8), in a room (u8: 0 or 1, version 34)
    windows the sun of noon falls in at (u8, at most MAX_SUN_WINDOWS; version 42): the middle, half the height, the way along to its side (3), metres into the room
    things in that sun (u8, at most MAX_SUN_THINGS; version 43): the lower corner (3), the upper one (3)
    plan (version 19: one sheet): cell size, x0, z0 (float32), nx, nz (u16), then nx * nz bytes, row by row from z0 up, each row from x0 east
    art meshes (u32, version 13: the hand-made town, docs/ARCHITECTURE.md, Hand-made art): prop states (u8), flags (u8: bit 0 drawn from both sides, a sheet; bit 1 it takes the
        occlusion map), material (u16),
        vertex count (u32), the vertices: position (3), unit normal (3), the place in the occlusion map (2: u, v in 0..1, v down); index count (u32, a multiple of 3), the
        indices (u32, each under the vertex count), each triangle clockwise seen from the side its normals face (the game's front). The occlusion map is
        data/town_ao.dds beside the file (ART_MAP), there when an art mesh takes it
    shots (u32, version 17: the framed shots, docs/DESIGN.md 3.7, scene/FramedShot.h): name, the eye (3), the point it looks at (3), at least 1 m apart
    ground (version 18: the map of the kinds of ground, docs/DESIGN.md 7.13, src/render/GroundMap.h): texel, x0, z0 (float32), nx, nz (u16), kind count (u8: GROUND_KINDS, or 0
        and nx = nz = 0 for a town without one: its terrain then keeps its material's colour); for each kind its colour in A (3), in B (3) (sRGB); the grass high on
        the island in A, in B, the scrub in A, in B (3 each); the height where the grass begins to grey and where it is grey, the size of a patch of scrub, its share,
        the size of the brush's noise, the width of an edge's blend (metres); then nx * nz texels of two bytes, row by row from z0 up, each row from x0 east: the kind
        (under the count) and how far the brush may move the edge there, in centimetres (island/ground.py brushes)
    shore (version 25: the distance of the sea from the coast, docs/DESIGN.md 6.6, island/land.py SHORE): texel, x0, z0, step (float32), nx, nz (u16; 0 and 0 for a town
        without one), then nx * nz bytes, row by row from z0 up, each row from x0 east: the distance of the middle of the texel from the coast in steps (0 on land, 255 that
        far or farther)
    rules (version 24: the rules of the day, docs/DESIGN.md 3.14, src/scene/Ledger.h, island/rules.py): things (u8, under MAX_RULE_NAMES), their names; facts (u8, at
        most MAX_FACTS), their names; results (u8, under MAX_RULE_NAMES), their names; rows (u16, under MAX_RULES): thing (u8), needed facts (u8, bits), forbidden
        facts (u8, bits), result (u8), every index under its count and every bit a fact named
    plants (version 29: docs/DESIGN.md 6.13, src/render/Plants.h, town/plants.py): prototypes (u8, under MAX_PLANT_SHAPES): name, material of the wood (u16), tied to a wall (u8, 0 or
        1), how pale the undersides of its leaves are (u8, 255: 1), vertex count (u32), the vertices: position (3), unit normal (3), the place in the leaf picture (2: u, v down; -1 for the wood and the core), the share of the sky it
        sees (0..1), leaf (0 wood, from 1 a core or a card of leaves, from 2 of petals); solid triangle count (u32), triangle count (u32), the indices (u32 each), the solid triangles first; then the
        plants (u32, under MAX_PLANTS): prototype (u8), prop states (u8), material of the leaves (u16), of the flowers (u16), the place of the foot (3), yaw, size
    grass (version 27: docs/DESIGN.md 6.13, src/render/Grass.h, town/tufts.py): squares (u32, under MAX_SQUARES), tufts (u32, under MAX_TUFTS); for each square how many
        tufts it has (u32); then the tufts, square by square, 28 bytes each (GRASS_TUFT): the foot (3), the height of the blades; the ground's normal (3 signed bytes of
        127ths), how light the clump is (the same); the way it leans (u8, 256 to a turn from +x toward +z), how far (u8, 255 to a radian), the radius (u8, 255 to
        0.25 m), the order (u8, 255 to 1, rising inside a square); the seed (u32: 24 bits, then ears, on the top of a thing, in B only)
    afloat (versions 32 and 39: what rides the water, docs/DESIGN.md 5.1, shaders/surge.hlsli): boats (u32, under MAX_AFLOAT), each the middle of its waterline x, z,
        its polygons: the first and how many (u32 each), the share of the everyday swell it takes (0 .. 1) and, for the rope of a boat, x, z of its end on the stone and of
        its end on the boat (a boat: zeros)
    hangs (version 36: what moves in the wind, docs/DESIGN.md 6.13, shaders/hanging.hlsli, island/mesh.py Mesh.hung): triangles (u32), 21 bytes each (HANGING), in the order of the polygons: the polygon (u32),
        how it hangs (u8: 1 a cloth, 2 one with something behind it, 3 a thing on a cord, 4 a board, 5 a pennant, 6 a sail, 7 washing before a wall, 8 the hook of a crane; HANG_KINDS more on the boats of the stage, twice that on the outer one as the storm left her), the way it faces (radians from +z toward
        +x, and whole turns: a number of its own), and for each of its three vertices the metres to what holds it
    rooms (version 38: the rooms a body walks in, docs/DESIGN.md 3.7, town/indoors.py walked): rooms (u8, under MAX_ROOMS), each its name, round (u8: 1 the circle in the square), x0, z0, x1, z1, the height of
        its floor and of its highest ceiling over that floor (float32)
"""
import math
import os
import shutil
import struct

import numpy as np

from island.parts import pieces

MAGIC = b"DLTOWN\0\0"
VERSION = 43
MAX_PARTS = 32                   # the parts of the look of one box (src/scene/Town.h ThingPart)
SOLID, TERRAIN, OVERLAY, WATER, COLLIDER, FOOTING, SHELL = 0, 1, 2, 3, 4, 5, 6      # COLLIDER (version 12): the solid of a piece that a hand-made mesh draws
EVENING, STORM, NOON, FESTIVAL = 1, 2, 4, 8      # the prop states, bits of a mask (src/scene/SceneData.h)
INTACT = NOON | EVENING | FESTIVAL               # the town before the storm: what stands in A
ALL_STATES = NOON | EVENING | FESTIVAL | STORM
NIGHT_MENDED, NIGHT_BROKEN = 16, 32              # the storm state of one night only: the aerial mended, or not
SAIL_HALF, SAIL_UP, SAIL_DOWN = 64, 128, 192      # how the sail of the festival's stage stands (src/scene/SceneData.h Sail), beside the states before the storm that a polygon is in
POLYGON_MASKS = tuple(before | night for night in (0, STORM, NIGHT_MENDED, NIGHT_BROKEN) for before in range(ALL_STATES + 1) if not before & STORM and before | night) + tuple(before | sail for sail in (SAIL_HALF, SAIL_UP, SAIL_DOWN) for before in range(1, ALL_STATES + 1) if not before & STORM)
VERBS = ("open", "push", "take", "give", "read")
MAX_SHOTS = 64
MAX_RULE_NAMES, MAX_FACTS, MAX_RULES = 64, 8, 256   # the table of the rules of the day (src/scene/Ledger.h kMaxFacts)
MAX_PLANT_SHAPES, MAX_PLANTS = 64, 65536           # the prototypes of the plants, and the plants
MAX_SQUARES, MAX_TUFTS = 4096, 65536
MAX_AFLOAT = 64
MAX_ROOMS = 64
AFLOAT = struct.Struct("<2f2I5f")
HANGING = np.dtype([("polygon", "<u4"), ("kind", "u1"), ("way", "<f4"), ("free", "<f4", 3)])          # a triangle that hangs in the wind
ABOARD_NONE, ABOARD_STAGE, ABOARD_LOST = 0, 1, 2                # what a hanging thing rides on: nothing, the boats of the stage, the outer one as the storm left her
HANG_KINDS, HANG_FREE = 8, 20.0      # the kinds, added once more for each number of ABOARD_; metres from what holds it (src/scene/TownTypes.h)
GRASS_TUFT = np.dtype([("foot", "<f4", 3), ("height", "<f4"), ("normal", "i1", 3), ("tone", "i1"), ("facing", "u1"), ("lean", "u1"), ("radius", "u1"), ("order", "u1"), ("seed", "<u4")])
GRASS_EARS, GRASS_BED = 1 << 24, 1 << 25          # the bits of a tuft's seed over its 24
GROUND_KINDS, MAX_GROUND = 9, 2048                # the kinds of ground (island/land.py GROUND kinds), the most texels a side
LARGEST = 10000.0                                 # UNITS: metres for a place: the largest number of the file (src/scene/TownFile.h kLargest)
MAX_ART, MAX_ART_VERTICES = 4096, 1 << 20       # art meshes, and the vertices (and triangles) of one
ART_BOTH, ART_MAPPED = 1, 2                       # the flags of an art mesh
ART_MAP = "town_ao.dds"                         # the occlusion map of the art meshes, beside the town file (src/scene/TownTypes.h kArtMap)
PLAN_EMPTY, PLAN_WATER, PLAN_CLIFF, PLAN_BUILDING, PLAN_STREET = range(5)
MAX_SUN_WINDOWS = 8          # KEEP IN SYNC: kMaxSunWindows of src/scene/TownTypes.h
MAX_SUN_THINGS = 12          # KEEP IN SYNC: kMaxSunThings there
MAX_POLYGONS, MAX_MATERIALS, MAX_PLACES, MAX_STREETS, MAX_THINGS, MAX_LAMPS, MAX_PLAN = 4000000, 4095, 1024, 1024, 64, 4096, 1024

class DltError(ValueError):
    """A file or a town that the game would refuse."""


def _name(text):
    """A text of the file: a byte of length and its letters. One that the byte cannot hold or the font cannot show is refused: cut, it would no longer be found in the table of the
    translation, whose keys are these texts."""
    try:
        raw = text.encode("ascii")
    except UnicodeEncodeError:
        raise DltError("a text with a letter outside ASCII: %r" % text) from None
    if len(raw) > 255:
        raise DltError("a text of %d bytes, 255 at most: %r" % (len(raw), text[:60]))
    return struct.pack("<B", len(raw)) + raw


class TownFile:
    """A town as the game has it, to be written. Everything is a plain list; `add_material` and `add_triangles` keep the indices."""

    def __init__(self, sea=-8.0):
        self.sea = float(sea)
        self.spawn = (0.0, 0.0, 0.0)
        self.yaw = 0.0
        self.pitch = 0.0
        self.start = 0
        self.materials = []          # (name, a, b, shines a, shines b)
        self.index = {}
        self.places = []             # (name, x, y, z)
        self.streets = []            # (name, kind, width, points (n, 3))
        self.heads = []              # arrays (m, 3) of (states, kind, material): one row for each triangle of a group
        self.tris = []               # arrays (m, 3, 3)
        self.things = []             # (name, verb, handle, [(state, states, material, centre, half, yaw, parts)], item, after, text, label): parts the look of the box
        #                              [(shape, place, size, yaw, tilt, colour, glow)], in the game's axes and the frame of the box ([] for the box itself); item is what a take gives and a give needs (the page of a read),
        #                              after the name of the thing that has to be open before this one is there ("" for none), text the line shown (a give has two, `given|refused`)
        self.sun_things = []         # (x, y, z, x, y, z): the two corners of a box that stands in that sun
        self.sun_windows = []        # (x, y, z, half high, along x, y, z, depth): the room lies on the side (-along z, along x)
        self.lamps = []              # (x, y, z, range, colour, intensity, flicker, states, in a room)
        self.plan = None             # (cell, x0, z0, nx, nz, sheet)
        self.art = []                # (states, flags, material, positions (n, 3), normals (n, 3), uvs (n, 2), indices (m, 3)), in the game's axes
        self.shots = []              # (name, eye (3), at (3)): the framed shots, in the game's axes
        self.ground = None           # (texel, x0, z0, colours A (GROUND_KINDS + 2, 3), colours B, slow (6), texels (nz, nx, 2) uint8: kind, brush): the map of the
        #                              kinds of ground; the two colours after the kinds are the grass high and the scrub, `slow` the six numbers after them (see above)
        self.shore = None            # (texel, x0, z0, step, distances (nz, nx) uint8): the distance of the sea from the coast (town.shore_of)
        self.rules = ([], [], [], [])  # (things, facts, results, rows of (thing, need, forbid, result)): island/rules.py cooked
        self.plant_shapes = []       # (name, material of the wood, tied to a wall (0, 1), how pale its leaves are underneath (0..255), vertices (n, 10), triangles (m, 3), how many are solid): the prototypes, in the game's axes
        self.plants = []             # (prototype, states, material of the leaves, of the flowers, foot (3), yaw, size)
        self.grass = (np.zeros(0, np.uint32), np.zeros(0, GRASS_TUFT))      # (how many tufts each square has, the tufts), as town/tufts.py cooks them
        self.rooms = []              # (name, round, x0, z0, x1, z1, floor, height of the ceiling): each room a body walks in
        self.afloat = []             # (x, z, first polygon, polygons, share of the swell, a rope's four numbers): each boat that rides the surge, its triangles added one after the other
        self.hangs = []              # arrays of HANGING, their polygons rising: what moves in the wind (`hang`)
        self.art_map = None          # the path of the occlusion map of the art meshes (town/dds.py), copied beside the town file by `write`

    def add_material(self, name, a, b, shines_a=False, shines_b=False):
        if name in self.index:
            return self.index[name]
        if len(self.materials) >= MAX_MATERIALS:
            raise DltError("more than %d materials" % MAX_MATERIALS)
        self.index[name] = len(self.materials)
        self.materials.append((name, tuple(float(c) for c in a), tuple(float(c) for c in b), bool(shines_a), bool(shines_b)))
        return self.index[name]

    def add_triangles(self, tris, states, kinds, materials):
        """Triangles of the town: `tris` (m, 3, 3), and for each its prop states (a mask of POLYGON_MASKS), kind (0 to 4) and material index, as arrays of m."""
        tris = np.asarray(tris, np.float32).reshape(-1, 3, 3)
        head = np.stack([np.asarray(states, np.uint8), np.asarray(kinds, np.uint8), np.asarray(materials, np.uint16)], axis=1) if len(tris) else np.zeros((0, 3), np.uint16)
        self.tris.append(tris)
        self.heads.append(head)

    def hang(self, rows, first, kept, aboard=ABOARD_NONE):
        """Notes what hangs of a mesh (Mesh.hangs `rows`) whose triangles stand from `first` on in the town but for those `kept` leaves out."""
        rows = [row for row in rows if kept[row[0]]]
        place = np.cumsum(kept) - 1
        out = np.zeros(len(rows), HANGING)
        for at, (i, kind, way, free) in zip(out, rows):
            at["polygon"], at["kind"], at["way"], at["free"] = first + place[i], kind + HANG_KINDS * aboard, way, free
        self.hangs.append(out)

    def triangle_count(self):
        return sum(len(t) for t in self.tris)

    # ---- writing
    def to_bytes(self):
        out = bytearray(MAGIC + struct.pack("<I", VERSION))
        out += struct.pack("<6fB", self.sea, *self.spawn, self.yaw, self.pitch, self.start)
        out += struct.pack("<I", len(self.materials))
        for name, a, b, sa, sb in self.materials:
            out += _name(name) + struct.pack("<6f2B", *a, *b, int(sa), int(sb))
        out += struct.pack("<I", len(self.places))
        for name, x, y, z in self.places:
            out += _name(name) + struct.pack("<3f", x, y, z)
        out += struct.pack("<I", len(self.streets))
        for name, kind, width, pts in self.streets:
            pts = np.asarray(pts, "<f4").reshape(-1, 3)
            out += _name(name) + struct.pack("<BfH", kind, width, len(pts)) + pts.tobytes()
        polygons = self.triangle_count()
        out += struct.pack("<I", polygons)
        for tris, head in zip(self.tris, self.heads):
            if not len(tris):
                continue
            rec = np.zeros(len(tris), dtype=[("m", "u1"), ("k", "u1"), ("mat", "<u2"), ("n", "u1"), ("v", "<f4", (9,))])
            rec["m"], rec["k"], rec["mat"], rec["n"] = head[:, 0], head[:, 1], head[:, 2], 3
            rec["v"] = tris.reshape(-1, 9)
            out += rec.tobytes()
        out += struct.pack("<I", len(self.things))
        for name, verb, handle, boxes, item, after, text, label in self.things:
            out += _name(name) + struct.pack("<B", VERBS.index(verb)) + _name(item) + _name(after) + _name(text) + _name(label) + struct.pack("<3fH", *handle, len(boxes))
            for state, states, material, centre, half, yaw, parts in boxes:
                out += struct.pack("<BBH7fB", state, states, material, *centre, *half, yaw, len(parts))
                for shape, place, size, pyaw, tilt, colour, glow in parts:
                    out += struct.pack("<B12f", shape, *place, *size, pyaw, tilt, *colour, glow)
        out += struct.pack("<I", len(self.lamps))
        for x, y, z, rng, col, inten, flick, states, room in self.lamps:
            out += struct.pack("<8f", x, y, z, rng, *col, inten) + struct.pack("<fBB", flick, states, room)
        if len(self.sun_windows) > MAX_SUN_WINDOWS:
            raise DltError("%d windows of the sun" % len(self.sun_windows))
        out += struct.pack("<B", len(self.sun_windows)) + b"".join(struct.pack("<8f", *w) for w in self.sun_windows)
        if len(self.sun_things) > MAX_SUN_THINGS:
            raise DltError("%d things in the sun of the windows" % len(self.sun_things))
        out += struct.pack("<B", len(self.sun_things)) + b"".join(struct.pack("<6f", *b) for b in self.sun_things)
        if self.plan is None:
            raise DltError("the town has no plan (the game reads one)")
        cell, x0, z0, nx, nz, sheet = self.plan
        out += struct.pack("<3fHH", cell, x0, z0, nx, nz) + np.asarray(sheet, np.uint8).tobytes()
        out += struct.pack("<I", len(self.art))
        for states, flags, material, pos, nrm, uv, idx in self.art:
            vert = np.concatenate([np.asarray(pos, "<f4"), np.asarray(nrm, "<f4"), np.asarray(uv, "<f4")], axis=1)
            idx = np.asarray(idx, "<u4").reshape(-1)
            out += struct.pack("<BBHI", states, flags, material, len(vert)) + vert.tobytes() + struct.pack("<I", len(idx)) + idx.tobytes()
        out += struct.pack("<I", len(self.shots))
        for name, eye, at in self.shots:
            out += _name(name) + struct.pack("<6f", *eye, *at)
        if self.ground is None:
            out += struct.pack("<3fHHB", 0.0, 0.0, 0.0, 0, 0, 0) + struct.pack("<18f", *([0.0] * 18))
        else:
            texel, x0, z0, col_a, col_b, slow, texels = self.ground
            texels = np.asarray(texels, np.uint8)
            nz, nx, _two = texels.shape
            out += struct.pack("<3fHHB", texel, x0, z0, nx, nz, GROUND_KINDS)
            for k in range(GROUND_KINDS + 2):
                out += struct.pack("<6f", *col_a[k], *col_b[k])
            out += struct.pack("<6f", *slow) + texels.tobytes()
        if self.shore is None:
            out += struct.pack("<4fHH", 0.0, 0.0, 0.0, 0.0, 0, 0)
        else:
            texel, x0, z0, step, distances = self.shore
            distances = np.asarray(distances, np.uint8)
            nz, nx = distances.shape
            out += struct.pack("<4fHH", texel, x0, z0, step, nx, nz) + distances.tobytes()
        things, facts, results, rows = self.rules
        if len(things) >= MAX_RULE_NAMES or len(facts) > MAX_FACTS or len(results) >= MAX_RULE_NAMES or len(rows) >= MAX_RULES:
            raise DltError("a table of rules too large for the game")
        for names in (things, facts, results):
            out += struct.pack("<B", len(names)) + b"".join(_name(n) for n in names)
        out += struct.pack("<H", len(rows))
        for row in rows:
            out += struct.pack("<4B", *row)
        if len(self.plant_shapes) >= MAX_PLANT_SHAPES or len(self.plants) >= MAX_PLANTS:
            raise DltError("%d prototypes and %d plants" % (len(self.plant_shapes), len(self.plants)))
        out += struct.pack("<B", len(self.plant_shapes))
        for name, wood, tied, pale, vertices, triangles, solid in self.plant_shapes:
            vertices = np.asarray(vertices, "<f4").reshape(-1, 10)
            triangles = np.asarray(triangles, "<u4").reshape(-1, 3)
            out += _name(name) + struct.pack("<HBBI", wood, tied, pale, len(vertices)) + vertices.tobytes() + struct.pack("<2I", solid, len(triangles)) + triangles.tobytes()
        out += struct.pack("<I", len(self.plants))
        for shape, states, material, petals, foot, yaw, size in self.plants:
            out += struct.pack("<BBHH5f", shape, states, material, petals, *foot, yaw, size)
        squares, tufts = self.grass
        if len(squares) >= MAX_SQUARES or len(tufts) >= MAX_TUFTS or int(squares.sum()) != len(tufts):
            raise DltError("%d tufts of grass in %d squares" % (len(tufts), len(squares)))
        out += struct.pack("<2I", len(squares), len(tufts)) + np.asarray(squares, "<u4").tobytes() + np.asarray(tufts, GRASS_TUFT).tobytes()
        out += struct.pack("<I", len(self.afloat))
        for boat in self.afloat:
            out += AFLOAT.pack(*boat)
        hangs = np.concatenate([np.zeros(0, HANGING), *self.hangs])
        hangs = hangs[np.argsort(hangs["polygon"], kind="stable")]
        out += struct.pack("<I", len(hangs)) + hangs.tobytes()
        if len(self.rooms) >= MAX_ROOMS:
            raise DltError("%d rooms" % len(self.rooms))
        out += struct.pack("<B", len(self.rooms))
        for name, is_round, *box in self.rooms:
            out += _name(name) + struct.pack("<B6f", is_round, *box)
        return bytes(out)

    def write(self, path):
        """Writes the file, and the occlusion map of its art meshes beside it; returns the size of the file."""
        mapped = any(flags & ART_MAPPED for _m, flags, *_rest in self.art)
        if mapped and self.art_map is None:
            raise DltError("art meshes without an occlusion map")
        data = self.to_bytes()
        with open(path, "wb") as f:
            f.write(data)
        if mapped:
            shutil.copyfile(self.art_map, os.path.join(os.path.dirname(os.path.abspath(path)), ART_MAP))
        return len(data)


# ------------------------------------------------------------------------------------------------------------------------------------- reading
class _Reader:
    def __init__(self, data):
        self.data, self.at = memoryview(data), 0

    def take(self, n):
        if len(self.data) - self.at < n:
            raise DltError("the town file is cut short or damaged (at byte %d)" % self.at)
        v = self.data[self.at:self.at + n]
        self.at += n
        return v

    def unpack(self, fmt):
        values = struct.unpack(fmt, self.take(struct.calcsize(fmt)))
        if not all(abs(v) <= LARGEST for v in values if isinstance(v, float)):      # (false for a nan too)
            raise DltError("a number that the game refuses (before byte %d)" % self.at)
        return values

    def floats(self, n):
        """The next n numbers as an array, each held to the limit of the game's reader."""
        values = np.frombuffer(bytes(self.take(4 * n)), "<f4")
        if not (np.abs(values) <= LARGEST).all():
            raise DltError("a number that the game refuses (before byte %d)" % self.at)
        return values

    def name(self):
        n = self.unpack("<B")[0]
        return bytes(self.take(n)).decode("ascii", "replace")

    def left(self):
        return len(self.data) - self.at


def read(path_or_bytes, geometry=False):
    """Reads a file the way `TownData::Parse` does and returns a summary dict (counts, the arrays of the polygons); raises DltError for everything that the game refuses.
    `geometry`: keep what is drawn and stood on as well, in the game's axes (tools/map/island/sense.py): `soup` (states, kind, material, vertices (n, 3)) of each polygon,
    `art_meshes` (states, material, positions (n, 3), indices (m, 3)), `lamp_list` (x, y, z, range, states) and `box_list` (states, centre, half size, yaw) of the
    boxes of the things."""
    data = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else open(path_or_bytes, "rb").read()
    r = _Reader(data)
    if bytes(r.take(8)) != MAGIC:
        raise DltError("not a town file")
    if r.unpack("<I")[0] != VERSION:
        raise DltError("a town file of another version (export it again)")
    sea, sx, sy, sz, yaw, pitch, start = r.unpack("<6fB")
    if start > 1:
        raise DltError("the start moment is %d" % start)
    out = dict(sea=sea, spawn=(sx, sy, sz), yaw=yaw, pitch=pitch, start=start)
    n = r.unpack("<I")[0]
    if n > MAX_MATERIALS:
        raise DltError("%d materials" % n)
    materials, colours = [], []
    for _ in range(n):
        name = r.name()
        v = r.unpack("<6f2B")
        materials.append(name)
        colours.append((tuple(v[0:3]), tuple(v[3:6]), bool(v[6]), bool(v[7])))       # sRGB of A, of B, shines in A, in B
    n = r.unpack("<I")[0]
    if n >= MAX_PLACES:
        raise DltError("%d places" % n)
    places = [(r.name(),) + r.unpack("<3f") for _ in range(n)]
    n = r.unpack("<I")[0]
    if n >= MAX_STREETS:
        raise DltError("%d streets" % n)
    streets = []
    for _ in range(n):
        name = r.name()
        kind, width, points = r.unpack("<BfH")
        if points < 2:
            raise DltError("street %s has %d points" % (name, points))
        streets.append((name, kind, width, r.floats(3 * points).reshape(-1, 3)))
    n = r.unpack("<I")[0]
    if n >= MAX_POLYGONS:
        raise DltError("%d polygons" % n)
    kinds = np.zeros(SHELL + 1, np.int64)
    masks = np.zeros(max(POLYGON_MASKS) + 1, np.int64)
    tri_only = True
    soup, art_meshes, lamp_list, box_list = [], [], [], []
    for _ in range(n):
        m, k, mat, c = r.unpack("<BBHB")
        if k > SHELL or m not in POLYGON_MASKS or c < 3 or mat >= len(materials):
            raise DltError("a polygon that the game refuses (states %d, kind %d, material %d, %d vertices)" % (m, k, mat, c))
        verts = r.floats(3 * c)
        kinds[k] += 1
        masks[m] += 1
        if geometry:
            soup.append((m, k, mat, verts.reshape(-1, 3)))
        tri_only = tri_only and c == 3
    n_shapes = pieces.FIRST + pieces.count()
    n_things = r.unpack("<I")[0]
    if n_things >= MAX_THINGS:
        raise DltError("%d things" % n_things)
    things, afters = [], []
    for _ in range(n_things):
        name = r.name()
        verb = r.unpack("<B")[0]
        item, after, text, label = r.name(), r.name(), r.name(), r.name()
        hx, hy, hz, boxes = r.unpack("<3fH")
        if verb >= len(VERBS) or boxes < 1 or not label:
            raise DltError("thing %s: verb %d, %d boxes" % (name, verb, boxes))
        if VERBS[verb] in ("take", "give") and not item:
            raise DltError("thing %s: a take or a give with no item" % name)
        afters.append((name, after))
        for _ in range(boxes):
            state, states, mat, cx, cy, cz, hx2, hy2, hz2, yaw2, n_parts = r.unpack("<BBH7fB")
            if state > 1 or not 1 <= states <= ALL_STATES or mat >= len(materials) or hx2 <= 0 or hy2 <= 0 or hz2 <= 0 or n_parts > MAX_PARTS:
                raise DltError("thing %s: a box that the game refuses" % name)
            box_list.append((states, (cx, cy, cz), (hx2, hy2, hz2), yaw2))
            for _ in range(n_parts):
                shape, *rest = r.unpack("<B12f")
                if shape >= n_shapes or min(rest[3:6]) <= 0 or not all(math.isfinite(v) for v in rest):
                    raise DltError("thing %s: a part of a look that the game refuses" % name)
        things.append(name)
    n_lamps = r.unpack("<I")[0]
    if n_lamps >= MAX_LAMPS:
        raise DltError("%d lamps" % n_lamps)
    for _ in range(n_lamps):
        x, y, z, rng, cr, cg, cb, inten = r.unpack("<8f")
        flick, states, room = r.unpack("<fBB")
        if rng <= 0 or inten < 0 or room > 1 or not 1 <= states <= ALL_STATES or not all(math.isfinite(v) for v in (x, y, z)):
            raise DltError("a lamp that the game refuses")
        lamp_list.append((x, y, z, rng, states))
    sun_windows = [r.unpack("<8f") for _ in range(r.unpack("<B")[0])]
    if len(sun_windows) > MAX_SUN_WINDOWS or any(not (w[3] > 0 and w[7] > 0 and math.hypot(w[4], w[6]) > 0.1) for w in sun_windows):
        raise DltError("a window of the sun that the game refuses")
    sun_things = [r.unpack("<6f") for _ in range(r.unpack("<B")[0])]
    if len(sun_things) > MAX_SUN_THINGS or any(not all(b[k] < b[k + 3] for k in range(3)) for b in sun_things):
        raise DltError("a thing in the sun of the windows that the game refuses")
    cell, x0, z0, nx, nz = r.unpack("<3fHH")
    if not (cell > 0 and 0 < nx <= MAX_PLAN and 0 < nz <= MAX_PLAN):
        raise DltError("a plan of %d x %d cells of %g m" % (nx, nz, cell))
    sheet = np.frombuffer(bytes(r.take(nx * nz)), np.uint8)
    if sheet.max(initial=0) > PLAN_STREET:
        raise DltError("a class of the plan that is not one")
    for name, after in afters:                                   # a thing comes after a thing of the town
        if after and after.removeprefix("!") not in things:
            raise DltError("thing %s comes after %s, which is not a thing" % (name, after))
    n_art = r.unpack("<I")[0]
    if n_art >= MAX_ART:
        raise DltError("%d art meshes" % n_art)
    art_triangles = 0
    for _ in range(n_art):
        states, flags, mat, nv = r.unpack("<BBHI")
        if states not in POLYGON_MASKS or flags & ~(ART_BOTH | ART_MAPPED) or mat >= len(materials) or states > ALL_STATES and materials[mat].startswith('glass') or not 3 <= nv <= MAX_ART_VERTICES:
            raise DltError("an art mesh that the game refuses (states %d, flags %d, material %d, %d vertices)" % (states, flags, mat, nv))
        vert = r.floats(8 * nv).reshape(nv, 8)
        ni = r.unpack("<I")[0]
        if ni == 0 or ni % 3 or ni > 3 * MAX_ART_VERTICES:
            raise DltError("an art mesh with %d indices" % ni)
        idx = np.frombuffer(bytes(r.take(4 * ni)), "<u4")
        if not np.isfinite(vert).all() or idx.max() >= nv:
            raise DltError("an art mesh with a vertex that is not a number or an index past its vertices")
        if (vert[:, 6:] < 0).any() or (vert[:, 6:] > 1).any():
            raise DltError("an art mesh with a place outside its occlusion map")
        art_triangles += ni // 3
        if geometry:
            art_meshes.append((states, mat, vert[:, :3], idx.reshape(-1, 3)))
    n_shots = r.unpack("<I")[0]
    if n_shots >= MAX_SHOTS:
        raise DltError("%d shots" % n_shots)
    shots = []
    for _ in range(n_shots):
        name = r.name()
        v = r.unpack("<6f")
        if not all(math.isfinite(c) for c in v) or sum((v[k + 3] - v[k]) ** 2 for k in range(3)) < 1.0:
            raise DltError("a shot that the game refuses (%s)" % name)
        shots.append(name)
    texel, gx0, gz0, gnx, gnz, n_kinds = r.unpack("<3fHHB")
    if n_kinds == 0:
        if gnx or gnz:
            raise DltError("a map of the ground without kinds")
        r.take(18 * 4)
        ground = None
    else:
        if n_kinds != GROUND_KINDS or not (texel > 0 and 0 < gnx <= MAX_GROUND and 0 < gnz <= MAX_GROUND):
            raise DltError("a map of the ground of %d kinds, %d x %d texels of %g m" % (n_kinds, gnx, gnz, texel))
        numbers = r.unpack("<%df" % (6 * (n_kinds + 2) + 6))
        if not all(math.isfinite(v) for v in numbers):
            raise DltError("a number of the map of the ground that is not finite")
        ground = np.frombuffer(bytes(r.take(2 * gnx * gnz)), np.uint8).reshape(gnz, gnx, 2)
        if ground[..., 0].max(initial=0) >= n_kinds:
            raise DltError("a kind of ground that is not one")
    texel, sx0, sz0, step, snx, snz = r.unpack("<4fHH")
    shore = None
    if snx or snz:
        if not (all(math.isfinite(v) for v in (texel, sx0, sz0, step)) and texel > 0 and step > 0 and 0 < snx <= MAX_GROUND and 0 < snz <= MAX_GROUND):
            raise DltError("a distance from the coast of %d x %d texels of %g m, steps of %g m" % (snx, snz, texel, step))
        shore = np.frombuffer(bytes(r.take(snx * snz)), np.uint8).reshape(snz, snx)
    rule_names = []
    for limit in (MAX_RULE_NAMES - 1, MAX_FACTS, MAX_RULE_NAMES - 1):
        n = r.unpack("<B")[0]
        if n > limit:
            raise DltError("%d names in the table of rules" % n)
        rule_names.append([r.name() for _ in range(n)])
    n_rules = r.unpack("<H")[0]
    if n_rules >= MAX_RULES:
        raise DltError("%d rules" % n_rules)
    named = (1 << len(rule_names[1])) - 1
    rules = []
    for _ in range(n_rules):
        thing, need, forbid, result = r.unpack("<4B")
        if thing >= len(rule_names[0]) or result >= len(rule_names[2]) or (need | forbid) & ~named:
            raise DltError("a rule that the game refuses (thing %d, facts %d and %d, result %d)" % (thing, need, forbid, result))
        rules.append((thing, need, forbid, result))
    plant_shapes = []
    n = r.unpack("<B")[0]
    if n >= MAX_PLANT_SHAPES:
        raise DltError("%d prototypes of plants" % n)
    for _ in range(n):
        name = r.name()
        wood, tied, pale, nv = r.unpack("<HBBI")
        if wood >= len(materials) or tied > 1 or not 3 <= nv <= MAX_ART_VERTICES:
            raise DltError("the prototype %s: material %d, %d vertices" % (name, wood, nv))
        vert = r.floats(10 * nv).reshape(nv, 10)
        solid, nt = r.unpack("<2I")
        if not 0 < nt <= MAX_ART_VERTICES or solid > nt:
            raise DltError("the prototype %s: %d triangles, %d solid" % (name, nt, solid))
        idx = np.frombuffer(bytes(r.take(12 * nt)), "<u4").reshape(nt, 3)
        if not np.isfinite(vert).all() or idx.max() >= nv:
            raise DltError("the prototype %s: a vertex that is not a number or an index past its vertices" % name)
        plant_shapes.append((name, wood, tied, pale, vert, idx, solid))
    n = r.unpack("<I")[0]
    if n >= MAX_PLANTS:
        raise DltError("%d plants" % n)
    plants = []
    for _ in range(n):
        shape, states, mat, petals, x, y, z, yaw, size = r.unpack("<BBHH5f")
        if shape >= len(plant_shapes) or not 1 <= states <= ALL_STATES or max(mat, petals) >= len(materials) or not all(math.isfinite(v) for v in (x, y, z, yaw)) or not 0 < size < 100:
            raise DltError("a plant that the game refuses (prototype %d, states %d, material %d, size %g)" % (shape, states, mat, size))
        plants.append((shape, states, mat, petals, (x, y, z), yaw, size))
    n_squares, n_tufts = r.unpack("<2I")
    if n_squares >= MAX_SQUARES or n_tufts >= MAX_TUFTS:
        raise DltError("%d tufts of grass in %d squares" % (n_tufts, n_squares))
    squares = np.frombuffer(bytes(r.take(4 * n_squares)), "<u4")
    if int(squares.sum()) != n_tufts:
        raise DltError("squares of grass of %d tufts, and %d tufts" % (int(squares.sum()), n_tufts))
    tufts = np.frombuffer(bytes(r.take(GRASS_TUFT.itemsize * n_tufts)), GRASS_TUFT)
    of = np.repeat(np.arange(n_squares), squares)
    if n_tufts and (not np.isfinite(tufts["foot"]).all() or not ((tufts["height"] > 0) & (tufts["height"] <= 1)).all()
                    or ((np.diff(tufts["order"].astype(int)) < 0) & (np.diff(of) == 0)).any()):
        raise DltError("a tuft of grass that the game refuses (a number, a height or the order)")
    n = r.unpack("<I")[0]
    if n >= MAX_AFLOAT:
        raise DltError("%d boats that ride the surge" % n)
    afloat = [r.unpack(AFLOAT.format) for _ in range(n)]
    for x, z, first, count, share, *ends in afloat:
        if not (abs(x) < 500 and all(map(math.isfinite, (z, *ends))) and 0 <= share <= 1) or first + count > int(kinds.sum()):
            raise DltError("a boat that rides the surge with polygons the town does not have")
    n = r.unpack("<I")[0]
    hangs = np.frombuffer(bytes(r.take(HANGING.itemsize * n)), HANGING)
    if n and ((np.diff(hangs["polygon"].astype(np.int64)) <= 0).any() or hangs["polygon"][-1] >= kinds.sum() or not np.isfinite(hangs["way"]).all()
              or not ((hangs["kind"] >= 1) & (hangs["kind"] <= HANG_KINDS * (1 + ABOARD_LOST))).all() or not ((hangs["free"] >= 0) & (hangs["free"] < HANG_FREE)).all()):
        raise DltError("a triangle that hangs in the wind as the game refuses it (its order, its kind, the way it faces or a length)")
    n = r.unpack("<B")[0]
    if n >= MAX_ROOMS:
        raise DltError("%d rooms" % n)
    rooms = [(r.name(), *r.unpack("<B6f")) for _ in range(n)]
    for name, is_round, x0, z0, x1, z1, _floor, high in rooms:
        if is_round > 1 or not (x0 < x1 and z0 < z1 and high > 0):
            raise DltError("the room %s has no extent" % name)
    if r.left():
        raise DltError("the town file has bytes after its end")
    out.update(materials=materials, colours=colours, places=places, streets=streets, polygons=int(kinds.sum()), kinds=kinds.tolist(), masks=masks[1:].tolist(), triangles_only=tri_only,
               things=things, lamps=n_lamps, sun_windows=sun_windows, sun_things=sun_things, plan=(cell, x0, z0, nx, nz), plan_sheet=sheet.reshape(nz, nx), art=n_art, art_triangles=art_triangles, shots=shots, ground=ground, shore=shore,
               rules=tuple(rule_names) + (rules,), plant_shapes=plant_shapes, plants=plants, grass=(squares, tufts), afloat=afloat, hangs=hangs, rooms=rooms, bytes=len(data))
    if geometry:
        out.update(soup=soup, art_meshes=art_meshes, lamp_list=lamp_list, box_list=box_list)
    return out