"""dlt.py - the file of the town that the game loads (data/town.dlt, version 18): a writer, and a reader that holds a file to every rule of src/scene/Town.h `TownData::Parse`.

The format is the one of `src/scene/Town.h`. This module has no other dependency than NumPy, so the map tool can write a town for the game (`dlmap build`, `dlmap play`) without
the game. A file that `read` accepts is a file that the game's parser accepts: the checks are the same
(the magic and the version, the counts under their limits, a polygon of 3 to 255 vertices on a material that exists, the moments 1 to 3, the plan as large as its size says, no byte
after the end), and `tests/test_town.cpp` reads the real file the same way.

Little-endian, every number a float32 unless said otherwise:

    magic (8 bytes) "DLTOWN" 0 0, version (u32)
    sea level, spawn x, y, z, yaw, pitch; the moment of the start (u8: 0 A, 1 B)
    2 lights (A, B): to the light (3), its colour (3), the sky top (3), the horizon (3), the bounce of the ground (3, version 15), the fog density, the mist
    density (version 15); the shade is not in the file since version 16: the game lights it with the sky (src/render/LightingSettings.h SkyLightOf)
    materials (u32): name (u8 length, bytes), colour in A (3), in B (3), shines in A (u8), in B (u8)
    places (u32): name, x, y, z
    streets (u32): name, kind (u8: bits 0-1 the shape, 0 street, 1 stair, 2 lane; bits 2-3 the moments the way is open in, 1 A, 2 B, 3 both), width, point count (u16), the points (x, y, z)
    polygons (u32): moment (u8: 1 A, 2 B, 3 both), kind (u8: 0 solid, 1 terrain, 2 overlay, 3 water, 4 collider: solid, never drawn), material (u16), vertex count (u8), the vertices
    things (u32): name, verb (u8: 0 open, 1 push, 2 take, 3 give, 4 read), item (name), after (name: a thing, or a big thing of the slots below), text (name), label (name: what the
        prompt calls it), handle (3), box count (u16), the boxes: state (u8),
        moment (u8), material (u16), centre (3), half size (3), yaw, part count (u8, at most 32), the parts of its look (none: the box itself is drawn): shape (u8: 0 cube,
        1 sphere, 2 cylinder), the place in the frame of the box (3: along its x, up, along its z), size (3), yaw, tilt, colour sRGB (3), glow
    overlooks (u32): name, x, y, z, radius
    lamps (u32): x, y, z, range, colour (3), intensity, flicker, moment (u8)
    plan: cell size, x0, z0 (float32), nx, nz (u16), then nx * nz bytes for A and nx * nz for B, row by row from z0 up, each row from x0 east
    slots (u32): name, x, y, z (the middle of the floor under what lies there), yaw, sites (u8: bit 0 soil, 1 sun, 2 roof, 3 wall, 4 sea), spans a gap (u8: 0 or 1)
    big things (u32): name, stuff (a name of src/scene/Ledger.h Name(Stuff)), material (u16), half size (3), home slot (u16); no two on one slot; part count (u8) and the parts
        of its look, as those of a box of a thing
    art meshes (u32, version 13: the hand-made town, docs/ARCHITECTURE.md, Hand-made art): moment (u8: 1 A, 2 B, 3 both), flags (u8: bit 0 drawn from both sides, a sheet; bit 1 it takes the
        occlusion map), material (u16),
        vertex count (u32), the vertices: position (3), unit normal (3), the place in the occlusion map (2: u, v in 0..1, v down); index count (u32, a multiple of 3), the
        indices (u32, each under the vertex count), each triangle clockwise seen from the side its normals face (the game's front). The occlusion map is
        data/town_ao.png beside the file (ART_MAP), there when an art mesh takes it
    grips (u32, version 14: the marked ledges that a jump catches, docs/DESIGN.md 3.7): a x, y (the top), z, b x, z, moment (u8: 1 A, 2 B, 3 both); at least
        0.2 m long
    shots (u32, version 17: the framed shots, docs/DESIGN.md 3.7, scene/FramedShot.h): name, the eye (3), the point it looks at (3), at least 1 m apart
    ground (version 18: the map of the kinds of ground, docs/DESIGN.md 7.13, src/render/GroundMap.h): texel, x0, z0 (float32), nx, nz (u16), kind count (u8: GROUND_KINDS, or 0
        and nx = nz = 0 for a town without one: its terrain then keeps its material's colour); for each kind its colour in A (3), in B (3) (sRGB); the grass high on
        the island in A, in B, the scrub in A, in B (3 each); the height where the grass begins to grey and where it is grey, the size of a patch of scrub, its share,
        the size of the brush's noise, the width of an edge's blend (metres); then nx * nz texels of two bytes, row by row from z0 up, each row from x0 east: the kind
        (under the count) and how far the brush may move the edge there, in centimetres (island/ground.py brushes)
"""
import math
import os
import shutil
import struct

import numpy as np

MAGIC = b"DLTOWN\0\0"
VERSION = 18
MAX_PARTS = 32                   # the parts of the look of one box (src/scene/Town.h ThingPart)
SOLID, TERRAIN, OVERLAY, WATER, COLLIDER = 0, 1, 2, 3, 4      # COLLIDER (version 12): the solid of a piece that a hand-made mesh draws
A, B, BOTH = 1, 2, 3
VERBS = ("open", "push", "take", "give", "read")
# the stuff of a big thing, by the names of src/scene/Ledger.h Name(Stuff): the game refuses a name it does not know
STUFF = ("olive seed", "fig seed", "vine seed", "raw timber", "tarred timber", "cordage", "tarred cordage", "paper", "produce", "canvas", "basket", "stone",
         "iron (shut)", "iron (open)", "ballast crate", "boat")
SOIL, SUN, ROOF, WALL, SEA = 1, 2, 4, 8, 16
MAX_SLOTS, MAX_BIGS, MAX_GRIPS, MAX_SHOTS = 256, 64, 256, 64
GROUND_KINDS, MAX_GROUND = 8, 2048                # the kinds of ground (island/land.py GROUND kinds), the most texels a side
MAX_ART, MAX_ART_VERTICES = 4096, 1 << 20       # art meshes, and the vertices (and triangles) of one
ART_BOTH, ART_MAPPED = 1, 2                       # the flags of an art mesh
ART_MAP = "town_ao.png"                         # the occlusion map of the art meshes, beside the town file (src/scene/Town.h kArtMap)
PLAN_EMPTY, PLAN_WATER, PLAN_CLIFF, PLAN_BUILDING, PLAN_STREET = range(5)
MAX_POLYGONS, MAX_MATERIALS, MAX_PLACES, MAX_STREETS, MAX_THINGS, MAX_OVERLOOKS, MAX_LAMPS, MAX_PLAN = 4000000, 1024, 1024, 1024, 64, 64, 4096, 1024

# The direction of the light of the two moments (src/scene/Town.h Light); its colours are the palette's (island/palette.py, written by tools/map/town). tests/test_style.cpp reads
# A_SUN_ELEVATION from this file (its copy of the sun says KEEP IN SYNC). Why 14 degrees: the sun falls on a face in three hard tones (shaders/lighting.hlsli ToonRampEdge: none below
# a cosine of 0.14, 0.46 of it up to 0.52, all of it above) and a flat sunlit surface has a cosine equal to the height of the sun, so it is in the middle tone for any sun between 8
# and 31 degrees; what the height changes is how much stands in the full tone and how long the shadows are (a wall of 4.5 m casts 18 m).
A_SUN_ELEVATION = 14.0
A_SUN_FROM = (-0.770, -0.638)   # the horizontal part of the direction toward the sun (x, z): the south-west


def sun_toward(elevation_deg, horizontal):
    """The unit vector toward the sun: `elevation_deg` over the horizon, along the horizontal direction `horizontal` (x, z)."""
    hx, hz = float(horizontal[0]), float(horizontal[1])
    n = math.hypot(hx, hz)
    e = math.radians(elevation_deg)
    return (round(hx / n * math.cos(e), 4), round(math.sin(e), 4), round(hz / n * math.cos(e), 4))


TO_LIGHT = {"A": sun_toward(A_SUN_ELEVATION, A_SUN_FROM), "B": (-0.30, 0.80, -0.52)}

# the light of a file that is not the island's (the tests of the format): plain white light and a grey-blue sky; the island's comes from its palette
PLAIN_LIGHT = {w: (TO_LIGHT[w], (1.0, 1.0, 1.0), (0.3, 0.4, 0.6), (0.6, 0.6, 0.6), (0.2, 0.2, 0.2), 0.002, 0.002) for w in ("A", "B")}


class DltError(ValueError):
    """A file or a town that the game would refuse."""


def moments_of(open_):
    """The moments mask (A 1, B 2) of a string such as 'AB' or 'A'."""
    return (A if "A" in open_ else 0) | (B if "B" in open_ else 0)


def _name(text):
    raw = text.encode("ascii", "replace")[:255]
    return struct.pack("<B", len(raw)) + raw


class TownFile:
    """A town as the game has it, to be written. Everything is a plain list; `add_material` and `add_triangles` keep the indices."""

    def __init__(self, sea=-8.0):
        self.sea = float(sea)
        self.spawn = (0.0, 0.0, 0.0)
        self.yaw = 0.0
        self.pitch = 0.0
        self.start = 0
        self.light = dict(PLAIN_LIGHT)    # w: (to the light, its colour, sky top, horizon, bounce, fog, mist)
        self.materials = []          # (name, a, b, shines a, shines b)
        self.index = {}
        self.places = []             # (name, x, y, z)
        self.streets = []            # (name, kind, width, points (n, 3))
        self.heads = []              # arrays (m, 3) of (moment, kind, material): one row for each triangle of a group
        self.tris = []               # arrays (m, 3, 3)
        self.things = []             # (name, verb, handle, [(state, moment, material, centre, half, yaw, parts)], item, after, text, label): parts the look of the box
        #                              [(shape, place, size, yaw, tilt, colour, glow)], in the game's axes and the frame of the box ([] for the box itself); item is what a take gives and a give needs (the page of a read),
        #                              after the name of the thing that has to be open before this one is there ("" for none), text the line shown (a give has two, `given|refused`)
        self.overlooks = []
        self.lamps = []              # (x, y, z, range, colour, intensity, flicker, moment)
        self.plan = None             # (cell, x0, z0, nx, nz, sheet A, sheet B)
        self.slots = []              # (name, (x, y, z), yaw, sites, spans): where a big thing can be put down (docs/DESIGN.md 3.10)
        self.bigs = []               # (name, stuff, material, half (3), home slot index, parts)
        self.art = []                # (moment, flags, material, positions (n, 3), normals (n, 3), uvs (n, 2), indices (m, 3)), in the game's axes
        self.grips = []              # ((ax, top, az), (bx, bz), moment): the marked ledges
        self.shots = []              # (name, eye (3), at (3)): the framed shots, in the game's axes
        self.ground = None           # (texel, x0, z0, colours A (GROUND_KINDS + 2, 3), colours B, slow (6), texels (nz, nx, 2) uint8: kind, brush): the map of the
        #                              kinds of ground; the two colours after the kinds are the grass high and the scrub, `slow` the six numbers after them (see above)
        self.art_map = None          # the path of the occlusion map of the art meshes (a PNG), copied beside the town file by `write`

    def add_material(self, name, a, b, shines_a=False, shines_b=False):
        if name in self.index:
            return self.index[name]
        if len(self.materials) >= MAX_MATERIALS:
            raise DltError("more than %d materials" % MAX_MATERIALS)
        self.index[name] = len(self.materials)
        self.materials.append((name, tuple(float(c) for c in a), tuple(float(c) for c in b), bool(shines_a), bool(shines_b)))
        return self.index[name]

    def add_triangles(self, tris, moments, kinds, materials):
        """Triangles of the town: `tris` (m, 3, 3), and for each its moment (1, 2 or 3), kind (0 to 4) and material index, as arrays of m."""
        tris = np.asarray(tris, np.float32).reshape(-1, 3, 3)
        head = np.stack([np.asarray(moments, np.uint8), np.asarray(kinds, np.uint8), np.asarray(materials, np.uint16)], axis=1) if len(tris) else np.zeros((0, 3), np.uint16)
        self.tris.append(tris)
        self.heads.append(head)

    def triangle_count(self):
        return sum(len(t) for t in self.tris)

    # ---- writing
    def to_bytes(self):
        out = bytearray(MAGIC + struct.pack("<I", VERSION))
        out += struct.pack("<6fB", self.sea, *self.spawn, self.yaw, self.pitch, self.start)
        for w in ("A", "B"):
            to_light, light, sky, horizon, bounce, fog, mist = self.light[w]
            out += struct.pack("<17f", *to_light, *light, *sky, *horizon, *bounce, fog, mist)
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
            for state, moment, material, centre, half, yaw, parts in boxes:
                out += struct.pack("<BBH7fB", state, moment, material, *centre, *half, yaw, len(parts))
                for shape, place, size, pyaw, tilt, colour, glow in parts:
                    out += struct.pack("<B12f", shape, *place, *size, pyaw, tilt, *colour, glow)
        out += struct.pack("<I", len(self.overlooks))
        for name, x, y, z, r in self.overlooks:
            out += _name(name) + struct.pack("<4f", x, y, z, r)
        out += struct.pack("<I", len(self.lamps))
        for x, y, z, rng, col, inten, flick, moment in self.lamps:
            out += struct.pack("<8f", x, y, z, rng, *col, inten) + struct.pack("<fB", flick, moment)
        if self.plan is None:
            raise DltError("the town has no plan (the game reads one)")
        cell, x0, z0, nx, nz, sheet_a, sheet_b = self.plan
        out += struct.pack("<3fHH", cell, x0, z0, nx, nz) + np.asarray(sheet_a, np.uint8).tobytes() + np.asarray(sheet_b, np.uint8).tobytes()
        out += struct.pack("<I", len(self.slots))
        for name, at, yaw, sites, spans in self.slots:
            out += _name(name) + struct.pack("<4fBB", *at, yaw, sites, int(bool(spans)))
        out += struct.pack("<I", len(self.bigs))
        for name, stuff, material, half, home, parts in self.bigs:
            out += _name(name) + _name(stuff) + struct.pack("<H3fHB", material, *half, home, len(parts))
            for shape, place, size, pyaw, tilt, colour, glow in parts:
                out += struct.pack("<B12f", shape, *place, *size, pyaw, tilt, *colour, glow)
        out += struct.pack("<I", len(self.art))
        for moment, flags, material, pos, nrm, uv, idx in self.art:
            vert = np.concatenate([np.asarray(pos, "<f4"), np.asarray(nrm, "<f4"), np.asarray(uv, "<f4")], axis=1)
            idx = np.asarray(idx, "<u4").reshape(-1)
            out += struct.pack("<BBHI", moment, flags, material, len(vert)) + vert.tobytes() + struct.pack("<I", len(idx)) + idx.tobytes()
        out += struct.pack("<I", len(self.grips))
        for (ax, top, az), (bx, bz), moment in self.grips:
            out += struct.pack("<5fB", ax, top, az, bx, bz, moment)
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
        return struct.unpack(fmt, self.take(struct.calcsize(fmt)))

    def name(self):
        n = self.unpack("<B")[0]
        return bytes(self.take(n)).decode("ascii", "replace")

    def left(self):
        return len(self.data) - self.at


def read(path_or_bytes, geometry=False):
    """Reads a file the way `TownData::Parse` does and returns a summary dict (counts, the arrays of the polygons); raises DltError for everything that the game refuses.
    `geometry`: keep what is drawn and stood on as well, in the game's axes (tools/map/sense.py): `soup` (moment, kind, material, vertices (n, 3)) of each polygon,
    `art_meshes` (moment, material, positions (n, 3), indices (m, 3)), `lamp_list` (x, y, z, range, moment) and `box_list` (moment, centre, half size, yaw) of the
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
    for _ in range(2):
        r.unpack("<17f")
    out = dict(sea=sea, spawn=(sx, sy, sz), yaw=yaw, pitch=pitch, start=start)
    n = r.unpack("<I")[0]
    if n >= MAX_MATERIALS:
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
        streets.append((name, kind, width, np.frombuffer(bytes(r.take(12 * points)), "<f4").reshape(-1, 3)))
    n = r.unpack("<I")[0]
    if n >= MAX_POLYGONS:
        raise DltError("%d polygons" % n)
    kinds = np.zeros(5, np.int64)
    moments = np.zeros(4, np.int64)
    tri_only = True
    soup, art_meshes, lamp_list, box_list = [], [], [], []
    for _ in range(n):
        m, k, mat, c = r.unpack("<BBHB")
        if k > COLLIDER or not 1 <= m <= 3 or c < 3 or mat >= len(materials):
            raise DltError("a polygon that the game refuses (moment %d, kind %d, material %d, %d vertices)" % (m, k, mat, c))
        verts = np.frombuffer(bytes(r.take(12 * c)), "<f4")
        if not np.isfinite(verts).all():
            raise DltError("a polygon with a vertex that is not a number")
        kinds[k] += 1
        moments[m] += 1
        if geometry:
            soup.append((m, k, mat, verts.reshape(-1, 3)))
        tri_only = tri_only and c == 3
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
            state, moment, mat, cx, cy, cz, hx2, hy2, hz2, yaw2, n_parts = r.unpack("<BBH7fB")
            if state > 1 or not 1 <= moment <= 3 or mat >= len(materials) or hx2 <= 0 or hy2 <= 0 or hz2 <= 0 or n_parts > MAX_PARTS:
                raise DltError("thing %s: a box that the game refuses" % name)
            box_list.append((moment, (cx, cy, cz), (hx2, hy2, hz2), yaw2))
            for _ in range(n_parts):
                shape, *rest = r.unpack("<B12f")
                if shape > 2 or min(rest[3:6]) <= 0 or not all(math.isfinite(v) for v in rest):
                    raise DltError("thing %s: a part of a look that the game refuses" % name)
        things.append(name)
    n = r.unpack("<I")[0]
    if n >= MAX_OVERLOOKS:
        raise DltError("%d overlooks" % n)
    for _ in range(n):
        r.name()
        *_, radius = r.unpack("<4f")
        if radius <= 0:
            raise DltError("an overlook with no radius")
    n = r.unpack("<I")[0]
    if n >= MAX_LAMPS:
        raise DltError("%d lamps" % n)
    for _ in range(n):
        x, y, z, rng, cr, cg, cb, inten = r.unpack("<8f")
        flick, moment = r.unpack("<fB")
        if rng <= 0 or inten < 0 or not 1 <= moment <= 3 or not all(math.isfinite(v) for v in (x, y, z)):
            raise DltError("a lamp that the game refuses")
        lamp_list.append((x, y, z, rng, moment))
    cell, x0, z0, nx, nz = r.unpack("<3fHH")
    if not (cell > 0 and 0 < nx <= MAX_PLAN and 0 < nz <= MAX_PLAN):
        raise DltError("a plan of %d x %d cells of %g m" % (nx, nz, cell))
    sheets = []
    for _ in range(2):
        sheet = np.frombuffer(bytes(r.take(nx * nz)), np.uint8)
        if sheet.max(initial=0) > PLAN_STREET:
            raise DltError("a class of the plan that is not one")
        sheets.append(sheet.reshape(nz, nx))
    n_slots = r.unpack("<I")[0]
    if n_slots >= MAX_SLOTS:
        raise DltError("%d slots" % n_slots)
    slots = []
    for _ in range(n_slots):
        name = r.name()
        x, y, z, yaw, sites, spans = r.unpack("<4fBB")
        if sites & ~31 or spans > 1 or not all(math.isfinite(v) for v in (x, y, z)):
            raise DltError("slot %s: one that the game refuses" % name)
        slots.append(name)
    n_bigs = r.unpack("<I")[0]
    if n_bigs >= MAX_BIGS:
        raise DltError("%d big things" % n_bigs)
    bigs, homes = [], set()
    for _ in range(n_bigs):
        name, stuff = r.name(), r.name()
        mat, hx, hy, hz, home, n_parts = r.unpack("<H3fHB")
        if stuff not in STUFF or mat >= len(materials) or min(hx, hy, hz) <= 0 or home >= n_slots or home in homes or n_parts > MAX_PARTS:
            raise DltError("big thing %s: one that the game refuses (%s, slot %d)" % (name, stuff, home))
        for _ in range(n_parts):
            shape, *rest = r.unpack("<B12f")
            if shape > 2 or min(rest[3:6]) <= 0 or not all(math.isfinite(v) for v in rest):
                raise DltError("big thing %s: a part of a look that the game refuses" % name)
        homes.add(home)
        bigs.append(name)
    for name, after in afters:                                   # a thing comes after a thing, or after a big thing (it is there while that stands in B: Things.h)
        if after and after not in things and after not in bigs:
            raise DltError("thing %s comes after %s, which is neither a thing nor a big thing" % (name, after))
    n_art = r.unpack("<I")[0]
    if n_art >= MAX_ART:
        raise DltError("%d art meshes" % n_art)
    art_triangles = 0
    for _ in range(n_art):
        moment, flags, mat, nv = r.unpack("<BBHI")
        if not 1 <= moment <= 3 or flags & ~(ART_BOTH | ART_MAPPED) or mat >= len(materials) or not 3 <= nv <= MAX_ART_VERTICES:
            raise DltError("an art mesh that the game refuses (moment %d, flags %d, material %d, %d vertices)" % (moment, flags, mat, nv))
        vert = np.frombuffer(bytes(r.take(32 * nv)), "<f4").reshape(nv, 8)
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
            art_meshes.append((moment, mat, vert[:, :3], idx.reshape(-1, 3)))
    n_grips = r.unpack("<I")[0]
    if n_grips >= MAX_GRIPS:
        raise DltError("%d grips" % n_grips)
    for _ in range(n_grips):
        ax, top, az, bx, bz, moment = r.unpack("<5fB")
        if not 1 <= moment <= 3 or not all(math.isfinite(v) for v in (ax, top, az, bx, bz)) or (bx - ax) ** 2 + (bz - az) ** 2 < 0.04:
            raise DltError("a grip that the game refuses (moment %d, from (%g, %g) to (%g, %g))" % (moment, ax, az, bx, bz))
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
    if r.left():
        raise DltError("the town file has bytes after its end")
    out.update(materials=materials, colours=colours, places=places, streets=streets, polygons=int(kinds.sum()), kinds=kinds.tolist(), moments=moments[1:].tolist(), triangles_only=tri_only,
               things=things, lamps=n, plan=(cell, x0, z0, nx, nz), plan_sheets=sheets, slots=slots, bigs=bigs, art=n_art, art_triangles=art_triangles, grips=n_grips, shots=shots, ground=ground, bytes=len(data))
    if geometry:
        out.update(soup=soup, art_meshes=art_meshes, lamp_list=lamp_list, box_list=box_list)
    return out