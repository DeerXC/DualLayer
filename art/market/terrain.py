"""The ground and the rock of the market drawn by the art (DESIGN 7.13; spec.ART market ground): the generator's ground and rock faces in the area are
colliders, so what the body walks on and is stopped by stays the plan's, and these are drawn instead.

The ground: the generator's gentle triangles of the area, taken from the blockout as they are, of material `ground_` (role grass): the town adds them as
terrain (town art_ground), so the terrain's shader draws them with the map of the kinds, the paths and the brush edges, as everywhere else; a vertex on the
area's edge is the same number as its neighbour's outside, so the smooth normals and the colours run on across it. They are the base the art changes.

The rock: the rock faces of the area and its ground steeper than a cliff's edge (land.CLIFF edge, where the map draws rock) cut into beds about 0.9 m deep that dip a little to the east (DESIGN 7.13 strata), each bed pushed out level from the
face, thin and thick beds in turn, so the cliff reads as stacked limestone with a ledge at every bed, lighter and darker beds; B greyer and darker.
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
from island import land

ROOT = Path(__file__).resolve().parents[2]
BLOCKOUT = ROOT / "build" / "art" / "market_blockout.glb"      # tools/harbour.ps1 -Area market writes it before the art is built
BED = 0.9                          # the depth of a bed of the rock
DIP = math.radians(4.0)            # the beds fall to the east by this much
PROUD = (0.04, 0.16, 0.03)         # how far a bed stands out of the plan's face: a thin bed, a thick bed (they alternate), and a little of chance
ROCK = ((0.86, 0.80, 0.68), (0.54, 0.49, 0.42), (0.74, 0.67, 0.55))      # the beds: pale limestone, a dark bed, a warm middle one
LEDGE = (0.30, 0.28, 0.25)         # the faces between two beds (the ledges' fronts and undersides)
STEEP = math.cos(math.radians(land.CLIFF["edge"]))     # ground steeper than the edge of a cliff (where the map draws rock) is rock: a normal's z under this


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


def from_tris(tris):
    bm = bmesh.new()
    for t in tris:
        bm.faces.new([bm.verts.new(tuple(float(c) for c in v)) for v in t])
    return bm


def steep(tris):
    """Which triangles (n, 3, 3) are steeper than the edge of a cliff."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    return np.abs(n[:, 2]) < STEEP * np.linalg.norm(n, axis=1)


def ground():
    """The gentle ground of the area, as the generator made it: one mesh in both moments, drawn as terrain; the steep ground is the rock's."""
    tris = blockout_tris("ground_AB")
    tris = tris[~steep(tris)]
    objects("ground", from_tris(tris), [kit.flat("ground_market", (0.5, 0.5, 0.4))], "AB")
    print("terrain: ground %d triangles" % len(tris))


def level(c):
    """The height of a point measured across the beds: the beds' planes are level(c) = k BED, falling to the east by DIP."""
    return c.z + c.x * math.tan(DIP)


def rock(moment):
    """The rock faces of the area in one moment: cut on the beds' planes, each bed's faces pushed out along their normal by the bed's own amount, the
    sides that the push opens between two beds left as the ledges."""
    g = blockout_tris("ground_AB")
    tris = np.concatenate([blockout_tris("rock_AB"), g[steep(g)]])                 # the rock faces and the steep ground
    bm = from_tris(tris)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    beds = 0
    if bm.verts:
        lo, hi = min(level(v.co) for v in bm.verts), max(level(v.co) for v in bm.verts)
        no = Vector((math.sin(DIP), 0.0, math.cos(DIP)))                         # the normal of z + x tan(dip) = k BED
        for k in range(int(math.floor(lo / BED)) + 1, int(math.floor(hi / BED)) + 1):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0.0, 0.0, k * BED)), plane_no=no, dist=1e-4)
        by_bed = {}
        for f in bm.faces:
            by_bed.setdefault(int(math.floor(level(f.calc_center_median()) / BED)), []).append(f)
        rng = random.Random(107)
        for k, faces in sorted(by_bed.items()):
            proud = PROUD[k % 2] + rng.uniform(0.0, PROUD[2])
            region = bmesh.ops.extrude_face_region(bm, geom=faces)
            tops = [e for e in region["geom"] if isinstance(e, bmesh.types.BMFace)]
            push = {}
            for f in tops:
                for v in f.verts:
                    push[v] = push.get(v, Vector()) + f.normal * f.calc_area()
            for v, n in push.items():
                n = Vector((n.x, n.y, 0.0))                                         # out level: a bed's top shows as a lit ledge, its foot as a shade
                if n.length > 1e-9:
                    v.co += n.normalized() * proud
            for f in tops:
                f.material_index = 1 + k % len(ROCK)                               # the sides the extrusion made keep index 0: the ledges
        beds = len(by_bed)
    mats = [kit.flat("rock_ledge_" + moment, LEDGE if moment == "A" else kit.faded(LEDGE))]
    mats += [kit.flat("rock_bed%d_%s" % (k, moment), c if moment == "A" else kit.faded(c)) for k, c in enumerate(ROCK)]
    objects("rock_" + moment, bm, mats, moment)
    print("terrain: rock %s %d triangles, %d beds" % (moment, len(tris), beds))


def build_ground():
    ground()


def build_rock():
    for moment in ("A", "B"):
        rock(moment)
