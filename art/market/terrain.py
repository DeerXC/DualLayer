"""The ground and the rock of the market drawn by the art (DESIGN 7.13; spec.ART market ground): the generator's ground and rock faces in the area are
colliders, so what the body walks on and is stopped by stays the plan's, and these are drawn instead.

The ground: the generator's gentle triangles of the area, taken from the blockout as they are, of material `ground_` (role grass): the town adds them as
terrain (town art_ground), so the terrain's shader draws them with the map of the kinds, the paths and the brush edges, as everywhere else; a vertex on the
area's edge is the same number as its neighbour's outside, so the smooth normals and the colours run on across it. They are the base the art changes.
Under the treads of the stall stair the drawn ground is cut along their outline and lies land.STAIR art_under lower: a tread is level with the ramp of the ground at its
middle, so the ramp came up to 7 cm through the back of every tread. The collider keeps the ramp.

The rock: the rock faces of the area and the ground it draws as rock (island/ground.py drawn_as_rock: where the map of the kinds draws rock, or grass steeper
than a cliff's edge), cut on even beds of land.CLIFF bed, dip and seam (the island outside sets rocks of a kit into its rock, island/parts/beds.py). Each bed stands out along its face's normal (on a cliff level, a lit ledge on top; on a slope of 30 degrees mostly up, a step) and the seam at its
foot is set back into the rock. Beds pushed out evenly stay parallel to the face and take the same light (in A's low sun a whole cliff read as one smooth
plane), so one bed leans back and the next overhangs: side by side they are lit differently. Lighter and darker beds; B greyer and darker. Where the rock
meets the ground (the edge of the rock's mesh) nothing is pushed, so no bed stands up out of the ground as a plate. Faces of a band that lie in one plane
are merged first (dissolve), so the beds cost about what the old cut did.
"""
import json
import math
import random
import struct
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import kit
import plan
from island import land, spec
from island.solids import cottage as COTTAGE, hall as HALL

ROOT = Path(__file__).resolve().parents[2]
BLOCKOUT = ROOT / "build" / "art" / "market_blockout.glb"      # tools/harbour.ps1 -Area market writes it before the art is built
CLIFF = land.CLIFF                 # beds `bed` m deep, falling `dip` m a metre to the east, a seam `seam` m high at the foot (the island's beds are land.BEDS)
RECESS = 0.08                      # how far a seam is set back into the rock
PROUD = (0.30, 0.20, 0.04)         # how far a bed stands out of the plan's face at its most: a leaning bed, an overhanging bed (they alternate), and a little of chance
LEAN = 0.8                         # the share of that lost across the bed: a leaning bed at its top, an overhanging one at its foot, so beds side by side face the light differently
FLAT = math.radians(4.0)           # faces of one band whose planes differ by less than this are merged before the beds are pushed out
ROCK = ((0.86, 0.80, 0.68), (0.54, 0.49, 0.42), (0.74, 0.67, 0.55))      # the beds: pale limestone, a dark bed, a warm middle one
UNDER_FLOOR = 0.1                  # m under the cottage's floor up to which the rock below it is drawn
BESIDE = 0.5                       # m from the wall of a house of the stall stair over which the beds come out to their full reach: none stands across its plinth
LEAN_IN = 0.005                    # the cut under the stall stair narrows toward its floor by this share: the terrain is drawn from above, and an upright side has no upper face
LEDGE = (0.42, 0.38, 0.33)         # the seams and the faces between two beds (the ledges' fronts and undersides)


def blockout_tris(name):
    """The triangles (n, 3, 3) of the blockout's mesh `name` (town/area.py) in the island's axes (x east, y north, z up), from glTF's (x, up, -north)."""
    data = BLOCKOUT.read_bytes()
    jlen, = struct.unpack_from("<I", data, 12)
    js = json.loads(data[20:20 + jlen])
    binary = data[28 + jlen:]
    for mesh in js["meshes"]:
        if mesh["name"] == name:
            acc = js["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
            view = js["bufferViews"][acc["bufferView"]]
            p = np.frombuffer(binary, np.float32, acc["count"] * 3, view.get("byteOffset", 0) + acc.get("byteOffset", 0)).reshape(-1, 3)
            return np.stack([p[:, 0], -p[:, 2], p[:, 1]], axis=1).reshape(-1, 3, 3)
    return np.zeros((0, 3, 3), np.float32)


def objects(name, bm, mats, moment):
    """One object for each material of the faces of `bm` (as kit.Builder.objects makes them: the export takes one material an object)."""
    for k, mat in enumerate(mats):
        part = bm.copy()
        bmesh.ops.delete(part, geom=[f for f in part.faces if f.material_index != k], context="FACES")
        if not part.faces:
            part.free()
            continue
        for f in part.faces:
            f.material_index = 0
        me = bpy.data.meshes.new("%s_%s" % (name, mat.name))
        part.to_mesh(me)
        part.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        ob["moment"] = moment
        bpy.context.scene.collection.objects.link(ob)
    bm.free()


def facing_up(tris):
    """The triangles, each wound so that its normal points up, out of the ground: the plan's cliff faces are wound the other way round than its steep ground."""
    down = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])[:, 2] < 0.0
    return np.where(down[:, None, None], tris[:, [0, 2, 1]], tris)


def from_tris(tris):
    bm = bmesh.new()
    for t in tris:
        bm.faces.new([bm.verts.new(tuple(float(c) for c in v)) for v in t])
    return bm


def ground():
    """The gentle ground of the area, as the generator made it, but cut out from under the treads of the stall stair: one mesh in both moments, drawn as terrain; the
    rest is the rock's."""
    tris = blockout_tris("ground_AB")
    bm = from_tris(tris)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)                       # its triangles share their edges, so a cut leaves no crack
    foot, head = (Vector(p) for p in spec.STALLSTAIR)
    up = (head - foot).normalized()
    left = Vector((-up.y, up.x))
    rows = [(foot + up * s + left * half, foot + up * s - left * half) for s, half in plan.STALL_FLIGHT]
    parts = [(r0, r1, l1, l0) for (l0, r0), (l1, r1) in zip(rows, rows[1:])]
    for part in parts:
        cut(bm, part)
    under = list({f for part in parts for f in inside(bm, part)})
    sides = bmesh.ops.extrude_face_region(bm, geom=under)       # the ground's edge along the treads goes straight down
    for v in sides["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co -= Vector((*(left * (LEAN_IN * (v.co.xy - foot).dot(left))), land.STAIR["art_under"]))
    bmesh.ops.delete(bm, geom=[f for f in under if f.is_valid], context="FACES")          # (the extrusion of an open sheet keeps the faces it copied)
    objects("ground", bm, [kit.flat("ground_market", (0.5, 0.5, 0.4))], "AB")
    print("terrain: ground %d triangles, %d faces under the stall stair" % (len(tris), len(under)))


def near(bm, corners):
    """The faces of `bm` whose boxes in plan touch that of an outline (corners (x, y))."""
    x0, x1 = min(p[0] for p in corners), max(p[0] for p in corners)
    y0, y1 = min(p[1] for p in corners), max(p[1] for p in corners)
    return [f for f in bm.faces if min(v.co.x for v in f.verts) < x1 and max(v.co.x for v in f.verts) > x0 and min(v.co.y for v in f.verts) < y1 and max(v.co.y for v in f.verts) > y0]


def ways_out(corners):
    """[(a point, the way out)] of the sides of a convex outline, its corners anticlockwise from above."""
    return [(Vector((p[0], p[1], 0.0)), Vector((q[1] - p[1], p[0] - q[0], 0.0)).normalized()) for p, q in zip(corners, corners[1:] + corners[:1])]


def inside(bm, corners):
    """The faces whose middle lies in a convex outline."""
    return [f for f in near(bm, corners) if all((f.calc_center_median() - p).dot(out) < 0.0 for p, out in ways_out(corners))]


def cut(bm, corners):
    """Cuts the faces near a convex outline along the lines of its sides, so that every face lies inside it or outside."""
    for p, out in ways_out(corners):
        faces = near(bm, corners)
        geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p, plane_no=out, dist=1e-4)


def level(c):
    """The height of a point measured across the beds, as the generator's cliffs measure it (parts/cliffs.py): a bed's foot is at level k bed."""
    return c.z + CLIFF["dip"] * c.x


def band(c):
    """The band a point lies in: (k, True) in the seam at the foot of bed k, (k, False) in the bed above it."""
    k = math.floor(level(c) / CLIFF["bed"])
    return k, level(c) - k * CLIFF["bed"] < CLIFF["seam"]


def key(c):
    """A point to the 0.1 mm, to know a vertex again after the extrusion has copied it."""
    return (round(c.x, 4), round(c.y, 4), round(c.z, 4))


def profile(k, c):
    """The share of its most by which bed k stands out at point c: an even bed leans back (all at its foot, 1 - LEAN at its top), an odd bed overhangs."""
    t = min(1.0, max(0.0, (level(c) - k * CLIFF["bed"] - CLIFF["seam"]) / (CLIFF["bed"] - CLIFF["seam"])))     # 0 at the bed's foot, 1 at its top
    return 1.0 - LEAN * (t if k % 2 == 0 else 1.0 - t)


def clear_of(bm, corners, floor=-math.inf):
    """Takes away what of the bank lies inside this outline (anticlockwise from above), inside a building: the plan's bank runs on under it. Its foot stood in the passage of the
    market hall before the shut door, and its beds, which stand out of the plan's face, came up to 0.2 m through the floor of the keeper's cottage and out through the
    walls of the houses of the stall stair. The edge that is left is the rock's rim, where no bed stands out, so along a wall the rock keeps to the plan's bank.
    What lies under `floor` stays: the cottage stands over the edge of the cliff, and without the rock under it the sky showed through below its corner."""
    cut(bm, corners)
    if math.isfinite(floor):
        faces = inside(bm, corners)
        geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((0.0, 0.0, floor)), plane_no=Vector((0.0, 0.0, 1.0)), dist=1e-4)
    bmesh.ops.delete(bm, geom=[f for f in inside(bm, corners) if f.calc_center_median().z > floor], context="FACES")


def box(x0, x1, y0, y1):
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def outline(h):
    """The outline of a house of plan.HOUSES at the faces of its walls."""
    along = Vector((math.cos(h["turn"]), math.sin(h["turn"])))
    into = Vector((-along.y, along.x))
    return tuple(Vector(h["front"]) + along * u + into * v for u, v in ((-h["w"] / 2, 0.0), (h["w"] / 2, 0.0), (h["w"] / 2, h["d"]), (-h["w"] / 2, h["d"])))


def distance(c, corners):
    """How far a point stands in plan from the sides of an outline."""
    at, best = Vector((c.x, c.y)), math.inf
    for p, q in zip(corners, corners[1:] + corners[:1]):
        t = min(1.0, max(0.0, (at - p).dot(q - p) / (q - p).length_squared))
        best = min(best, (at - p - (q - p) * t).length)
    return best


def rock(moment):
    """The rock faces of the area in one moment: cut on the planes of the beds and of their seams, each band's faces pushed out along their normal (a bed
    by its own amount, a seam back into the rock), the sides that the push opens between two bands left as the ledges."""
    tris = facing_up(np.concatenate([blockout_tris("rock_AB"), blockout_tris("steep_AB")]))
    bm = from_tris(tris)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    clear_of(bm, box(HALL.X0 + 0.2, HALL.X1 - 0.2, HALL.Y0 + 0.2, HALL.Y1 - 0.2))
    half = COTTAGE.WALL / 2
    cottage = box(COTTAGE.cottage_x(half - COTTAGE.HALF), COTTAGE.cottage_x(COTTAGE.HALF - half), COTTAGE.cottage_y(half), COTTAGE.cottage_y(COTTAGE.D - half))
    floor = COTTAGE.FLOOR - UNDER_FLOOR
    clear_of(bm, cottage, floor)
    walls = [outline(house) for house in plan.HOUSES.values()]
    for corners in walls:
        clear_of(bm, corners)
    no = Vector((CLIFF["dip"], 0.0, 1.0)).normalized()                            # the normal of the planes z + dip x = constant
    lo, hi = min(level(v.co) for v in bm.verts), max(level(v.co) for v in bm.verts)
    for k in range(int(math.floor(lo / CLIFF["bed"])), int(math.floor(hi / CLIFF["bed"])) + 1):
        for z in (k * CLIFF["bed"], k * CLIFF["bed"] + CLIFF["seam"]):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0.0, 0.0, z)), plane_no=no, dist=1e-4)
    for f in bm.faces:                                                            # a seam and the beds on both sides of it differ, so no merge crosses a band
        k, seam = band(f.calc_center_median())
        f.material_index = 0 if seam else 1 + k % len(ROCK)
    bmesh.ops.dissolve_limit(bm, angle_limit=FLAT, use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={"MATERIAL"})
    rim = {key(v.co) for e in bm.edges if e.is_boundary for v in e.verts}     # where the rock meets the ground: stays on the plan's face
    bands = {}
    for f in bm.faces:
        bands.setdefault(band(f.calc_center_median()), []).append(f)
    rng = random.Random(107)
    for (k, seam), faces in sorted(bands.items()):
        most = PROUD[k % 2] + rng.uniform(0.0, PROUD[2])
        for f in faces:
            f.material_index = 0                                                  # the sides the extrusion makes copy it: the ledges
        region = bmesh.ops.extrude_face_region(bm, geom=faces)
        tops = [e for e in region["geom"] if isinstance(e, bmesh.types.BMFace)]
        push = {}
        for f in tops:
            for v in f.verts:
                push[v] = push.get(v, Vector()) + f.normal * f.calc_area()
        for v, n in push.items():
            if n.length > 1e-9 and key(v.co) not in rim:
                share = min(1.0, min(distance(v.co, corners) for corners in walls) / BESIDE)
                v.co += n.normalized() * share * (-RECESS if seam else most * profile(k, v.co))   # on a cliff out level, on a slope mostly up (a step)
                if all((v.co - p).dot(out) < 0.0 for p, out in ways_out(cottage)):
                    v.co.z = min(v.co.z, floor)                                   # no bed comes up through the cottage's floor
        for f in tops:
            f.material_index = 0 if seam else 1 + k % len(ROCK)
    mats = [kit.flat("rock_ledge_" + moment, LEDGE if moment == "A" else kit.faded(LEDGE))]
    mats += [kit.flat("rock_bed%d_%s" % (k, moment), c if moment == "A" else kit.faded(c)) for k, c in enumerate(ROCK)]
    objects("rock_" + moment, bm, mats, moment)
    print("terrain: rock %s %d triangles of the plan, %d bands" % (moment, len(tris), len(bands)))


def build_ground():
    ground()


def build_rock():
    for moment in ("A", "B"):
        rock(moment)
