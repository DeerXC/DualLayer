"""dlt.py - the file of the town that the game loads (data/town.dlt, version 6): a writer, and a reader that holds a file to every rule of src/scene/Town.h `TownData::Parse`.

The format is the one of `tools/layout/city_model.py export` (its docstring is the description) and of `src/scene/Town.h`. This module has no other dependency than NumPy, so the study
can write a town for the game (`dlmap export`, `dlmap play`) without the model of the game. A file that `read` accepts is a file that the game's parser accepts: the checks are the same
(the magic and the version, the counts under their limits, a polygon of 3 to 255 vertices on a material that exists, the moments 1 to 3, the plan as large as its size says, no byte
after the end), and `tests/test_town.cpp` reads the real file the same way.

Little-endian, every number a float32 unless said otherwise:

    magic (8 bytes) "DLTOWN" 0 0, version (u32)
    sea level, spawn x, y, z, yaw, pitch; the moment of the start (u8: 0 A, 1 B)
    2 lights (A, B): to the light (3), its colour (3), the shade (3), the sky top (3), the horizon (3), the fog density
    materials (u32): name (u8 length, bytes), colour in A (3), in B (3), shines in A (u8), in B (u8)
    places (u32): name, x, y, z
    streets (u32): name, kind (u8: 0 street, 1 stair, 2 lane), width, point count (u16), the points (x, y, z)
    polygons (u32): moment (u8: 1 A, 2 B, 3 both), kind (u8: 0 solid, 1 terrain, 2 overlay, 3 water), material (u16), vertex count (u8), the vertices
    things (u32): name, verb (u8), handle (3), box count (u16), the boxes: state (u8), moment (u8), material (u16), centre (3), half size (3), yaw
    steps (u32): name, kind (u8: 0 a thing, 1 the lantern), x, y, z
    emblems (u32): glyph, bell (names), x, y, z, size, shape (u8)
    overlooks (u32): name, x, y, z, radius
    lamps (u32): x, y, z, range, colour (3), intensity, flicker, moment (u8), kind (u8)
    plan: cell size, x0, z0 (float32), nx, nz (u16), then nx * nz bytes for A and nx * nz for B, row by row from z0 up, each row from x0 east
"""
import math
import struct

import numpy as np

MAGIC = b"DLTOWN\0\0"
VERSION = 6
SOLID, TERRAIN, OVERLAY, WATER = 0, 1, 2, 3
A, B, BOTH = 1, 2, 3
VERBS = ("open", "push", "lay", "ring", "lower")
STEP_THING, STEP_LANTERN = 0, 1
PLAN_EMPTY, PLAN_WATER, PLAN_CLIFF, PLAN_BUILDING, PLAN_STREET = range(5)
MAX_POLYGONS, MAX_MATERIALS, MAX_PLACES, MAX_STREETS, MAX_THINGS, MAX_EMBLEMS, MAX_OVERLOOKS, MAX_LAMPS, MAX_PLAN = 4000000, 1024, 1024, 1024, 64, 16, 64, 4096, 1024

# The light of the two moments (src/scene/Town.h Light): to the light, its colour, the shade, the sky top, the horizon, the fog. tests/test_style.cpp reads A_SUN_ELEVATION from this
# file (its copy of the sun says KEEP IN SYNC). Why 14 degrees: the sun falls on a face in three hard tones (shaders/lighting.hlsli ToonRampEdge: none below a cosine of 0.14, 0.46 of
# it up to 0.52, all of it above) and a flat sunlit surface has a cosine equal to the height of the sun, so it is in the middle tone for any sun between 8 and 31 degrees; what the height
# changes is how much stands in the full tone and how long the shadows are (a wall of 4.5 m casts 18 m). B: the moon is silver, the sky light a lavender-grey, the haze a pale grey-blue:
# weathered stone in the moonlight, not a town under ice.
A_SUN_ELEVATION = 14.0
A_SUN_FROM = (-0.770, -0.638)   # the horizontal part of the direction toward the sun (x, z): the south-west


def sun_toward(elevation_deg, horizontal):
    """The unit vector toward the sun: `elevation_deg` over the horizon, along the horizontal direction `horizontal` (x, z)."""
    hx, hz = float(horizontal[0]), float(horizontal[1])
    n = math.hypot(hx, hz)
    e = math.radians(elevation_deg)
    return (round(hx / n * math.cos(e), 4), round(math.sin(e), 4), round(hz / n * math.cos(e), 4))


LIGHT = {
    "A": (sun_toward(A_SUN_ELEVATION, A_SUN_FROM), (1.06, 0.86, 0.64), (0.36, 0.27, 0.52), (0.74, 0.48, 0.52), (0.99, 0.80, 0.62), 0.0020),
    "B": ((-0.30, 0.80, -0.52), (0.92, 0.98, 1.10), (0.30, 0.33, 0.43), (0.16, 0.19, 0.29), (0.45, 0.49, 0.56), 0.0036),
}


class DltError(ValueError):
    """A file or a town that the game would refuse."""


def _name(text):
    raw = text.encode("ascii", "replace")[:255]
    return struct.pack("<B", len(raw)) + raw


class TownFile:
    """A town as the game has it, to be written. Everything is a plain list; `add_material` and `add_polygons` keep the indices."""

    def __init__(self, sea=-8.0):
        self.sea = float(sea)
        self.spawn = (0.0, 0.0, 0.0)
        self.yaw = 0.0
        self.pitch = 0.0
        self.start = 0
        self.light = dict(LIGHT)
        self.materials = []          # (name, a, b, shines a, shines b)
        self.index = {}
        self.places = []             # (name, x, y, z)
        self.streets = []            # (name, kind, width, points (n, 3))
        self.poly_head = []          # (moment, kind, material, vertex count) as arrays, see add_polygons
        self.poly_vertices = []      # the vertices of the same, (n, 3) arrays
        self.heads = []              # arrays (m, 3) of (moment, kind, material): one row for each triangle of a group
        self.tris = []               # arrays (m, 3, 3)
        self.things = []             # (name, verb, handle, [(state, moment, material, centre, half, yaw)])
        self.steps = []              # (name, kind, (x, y, z))
        self.emblems = []
        self.overlooks = []
        self.lamps = []              # (x, y, z, range, colour, intensity, flicker, moment, kind)
        self.plan = None             # (cell, x0, z0, nx, nz, sheet A, sheet B)

    def add_material(self, name, a, b, shines_a=False, shines_b=False):
        if name in self.index:
            return self.index[name]
        if len(self.materials) >= MAX_MATERIALS:
            raise DltError("more than %d materials" % MAX_MATERIALS)
        self.index[name] = len(self.materials)
        self.materials.append((name, tuple(float(c) for c in a), tuple(float(c) for c in b), bool(shines_a), bool(shines_b)))
        return self.index[name]

    def add_triangles(self, tris, moments, kinds, materials):
        """Triangles of the town: `tris` (m, 3, 3), and for each its moment (1, 2 or 3), kind (0 to 3) and material index, as arrays of m."""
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
            to_light, light, shade, sky, horizon, fog = self.light[w]
            out += struct.pack("<16f", *to_light, *light, *shade, *sky, *horizon, fog)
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
        for name, verb, handle, boxes in self.things:
            out += _name(name) + struct.pack("<B3fH", VERBS.index(verb), *handle, len(boxes))
            for state, moment, material, centre, half, yaw in boxes:
                out += struct.pack("<BBH7f", state, moment, material, *centre, *half, yaw)
        out += struct.pack("<I", len(self.steps))
        for name, kind, at in self.steps:
            out += _name(name) + struct.pack("<B3f", kind, *at)
        out += struct.pack("<I", len(self.emblems))
        for glyph, bell, x, y, z, size, shape in self.emblems:
            out += _name(glyph) + _name(bell) + struct.pack("<4fB", x, y, z, size, shape)
        out += struct.pack("<I", len(self.overlooks))
        for name, x, y, z, r in self.overlooks:
            out += _name(name) + struct.pack("<4f", x, y, z, r)
        out += struct.pack("<I", len(self.lamps))
        for x, y, z, rng, col, inten, flick, moment, kind in self.lamps:
            out += struct.pack("<8f", x, y, z, rng, *col, inten) + struct.pack("<fBB", flick, moment, kind)
        if self.plan is None:
            raise DltError("the town has no plan (the game reads one)")
        cell, x0, z0, nx, nz, sheet_a, sheet_b = self.plan
        out += struct.pack("<3fHH", cell, x0, z0, nx, nz) + np.asarray(sheet_a, np.uint8).tobytes() + np.asarray(sheet_b, np.uint8).tobytes()
        return bytes(out)

    def write(self, path):
        data = self.to_bytes()
        with open(path, "wb") as f:
            f.write(data)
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


def read(path_or_bytes):
    """Reads a file the way `TownData::Parse` does and returns a summary dict (counts, the arrays of the polygons); raises DltError for everything that the game refuses."""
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
        r.unpack("<16f")
    out = dict(sea=sea, spawn=(sx, sy, sz), yaw=yaw, pitch=pitch, start=start)
    n = r.unpack("<I")[0]
    if n >= MAX_MATERIALS:
        raise DltError("%d materials" % n)
    materials = []
    for _ in range(n):
        name = r.name()
        r.unpack("<6f2B")
        materials.append(name)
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
    kinds = np.zeros(4, np.int64)
    moments = np.zeros(4, np.int64)
    tri_only = True
    for _ in range(n):
        m, k, mat, c = r.unpack("<BBHB")
        if k > 3 or not 1 <= m <= 3 or c < 3 or mat >= len(materials):
            raise DltError("a polygon that the game refuses (moment %d, kind %d, material %d, %d vertices)" % (m, k, mat, c))
        verts = np.frombuffer(bytes(r.take(12 * c)), "<f4")
        if not np.isfinite(verts).all():
            raise DltError("a polygon with a vertex that is not a number")
        kinds[k] += 1
        moments[m] += 1
        tri_only = tri_only and c == 3
    n_things = r.unpack("<I")[0]
    if n_things >= MAX_THINGS:
        raise DltError("%d things" % n_things)
    things = []
    for _ in range(n_things):
        name = r.name()
        verb, hx, hy, hz, boxes = r.unpack("<B3fH")
        if verb > 4 or boxes < 1:
            raise DltError("thing %s: verb %d, %d boxes" % (name, verb, boxes))
        for _ in range(boxes):
            state, moment, mat, cx, cy, cz, hx2, hy2, hz2, yaw2 = r.unpack("<BBH7f")
            if state > 1 or not 1 <= moment <= 3 or mat >= len(materials) or hx2 <= 0 or hy2 <= 0 or hz2 <= 0:
                raise DltError("thing %s: a box that the game refuses" % name)
        things.append(name)
    n = r.unpack("<I")[0]
    if n >= MAX_THINGS:
        raise DltError("%d steps" % n)
    steps = []
    for _ in range(n):
        name = r.name()
        kind, x, y, z = r.unpack("<B3f")
        if kind > 1:
            raise DltError("step %s: kind %d" % (name, kind))
        steps.append(name)
    n = r.unpack("<I")[0]
    if n >= MAX_EMBLEMS:
        raise DltError("%d emblems" % n)
    for _ in range(n):
        r.name()
        r.name()
        _, _, _, size, shape = r.unpack("<4fB")
        if shape > 2 or size <= 0:
            raise DltError("an emblem that the game refuses")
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
        flick, moment, kind = r.unpack("<fBB")
        if rng <= 0 or inten < 0 or not 1 <= moment <= 3 or kind > 4 or not all(math.isfinite(v) for v in (x, y, z)):
            raise DltError("a lamp that the game refuses")
    cell, x0, z0, nx, nz = r.unpack("<3fHH")
    if not (cell > 0 and 0 < nx <= MAX_PLAN and 0 < nz <= MAX_PLAN):
        raise DltError("a plan of %d x %d cells of %g m" % (nx, nz, cell))
    sheets = []
    for _ in range(2):
        sheet = np.frombuffer(bytes(r.take(nx * nz)), np.uint8)
        if sheet.max(initial=0) > PLAN_STREET:
            raise DltError("a class of the plan that is not one")
        sheets.append(sheet.reshape(nz, nx))
    if r.left():
        raise DltError("the town file has bytes after its end")
    out.update(materials=materials, places=places, streets=streets, polygons=int(kinds.sum()), kinds=kinds.tolist(), moments=moments[1:].tolist(), triangles_only=tri_only,
               things=things, steps=steps, lamps=n, plan=(cell, x0, z0, nx, nz), plan_sheets=sheets, bytes=len(data))
    return out
