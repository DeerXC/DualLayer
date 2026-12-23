"""The blockout of an area of the town as a glTF 2.0 binary (.glb), for modelling the hand-made town over it in Blender (docs/ARCHITECTURE.md, Hand-made art).

What it holds, from the town that `dlmap build` writes (a dlt.TownFile, so what is exported is what the game loads):
    the triangles whose middle lies in the area, one mesh for each kind and mask of prop states ("solid_AB", "terrain_AB", "overlay_A", "solid_m4"
        for noon alone, ...), coloured by their material in A;
    the ground and the rock faces that the art draws (spec.ART ground), colliders, as meshes of their own: the gentle ground ("ground_AB"), the ground it
        draws as rock (island/ground.py drawn_as_rock, of material "ground rock": "steep_AB") and the rock faces ("rock_AB");
    the ways that pass through it as flat ribbons 3 cm over their line ("way_<name>"), the ground a body walks on;
    a camera at the eye of the first frame, turned as the game turns it ("first_frame").

Axes: the game is left-handed with +Y up (x, up, z = north); glTF is right-handed with +Y up and +Z toward the viewer, so a point is written (x, y, -z). Blender's importer
turns glTF's Y up into its own Z up, which makes Blender's axes the island's: x east, y north, z up. The mirror turns the winding of every triangle; the game draws its
triangles from both sides, and so do these materials (doubleSided).
"""
import json
import math
import struct

import numpy as np

from dlt import ALL_STATES, COLLIDER, INTACT, OVERLAY, POLYGON_MASKS, SOLID, STORM, TERRAIN, WATER

KIND_NAMES = {SOLID: "solid", TERRAIN: "terrain", OVERLAY: "overlay", WATER: "water", COLLIDER: "collider"}
MOMENT_NAMES = {INTACT: "A", STORM: "B", ALL_STATES: "AB"}   # the prop states of a triangle, by the name of its moments
EYE = 1.6                 # UNITS: metres: the eye over the feet at the spawn
WAY_LIFT = 0.03           # UNITS: metres: a ribbon of a way over its line, so that it shows over the ground


def moment_name(mask):
    """The name of a mask of prop states in a mesh's name: A, B or AB for the three that name moments, "m" and the mask for any other (every mask that a
    polygon may have gets a mesh, so no triangle is left out of the area)."""
    return MOMENT_NAMES.get(mask, "m%d" % mask)


def to_gltf(v):
    """Game coordinates (..., 3) to glTF's: the same x and up, z mirrored."""
    v = np.array(v, np.float32)
    v[..., 2] *= -1.0
    return v


def linear(c):
    """An sRGB colour (3) to linear light, as glTF's vertex colours are."""
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ribbon(points, width):
    """Two triangles for each segment of a polyline (n, 3) in game coordinates, `width` across, flat at the height of its points."""
    p = np.asarray(points, np.float32)
    out = []
    for a, b in zip(p, p[1:]):
        d = np.array([b[0] - a[0], b[2] - a[2]], np.float32)
        L = float(np.hypot(*d))
        if L < 1e-6:
            continue
        side = np.array([-d[1], 0.0, d[0]], np.float32) / L * (width / 2)
        lift = np.array([0.0, WAY_LIFT, 0.0], np.float32)
        a0, a1, b0, b1 = a - side + lift, a + side + lift, b - side + lift, b + side + lift
        out += [(a0, a1, b1), (a0, b1, b0)]
    return np.array(out, np.float32).reshape(-1, 3, 3)


def quat_mul(q, r):
    x1, y1, z1, w1 = q
    x2, y2, z2, w2 = r
    return (w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2)


def camera_rotation(yaw, pitch):
    """The rotation (x, y, z, w) of a glTF camera (it looks down its -Z) that looks where the game's camera of this yaw and pitch looks. The game's forward is
    (sin yaw cos pitch, sin pitch, cos yaw cos pitch); in glTF it is (sin yaw cos pitch, sin pitch, -cos yaw cos pitch): a turn of -yaw round Y after a turn of pitch round X."""
    qy = (0.0, math.sin(-yaw / 2), 0.0, math.cos(-yaw / 2))
    qx = (math.sin(pitch / 2), 0.0, 0.0, math.cos(pitch / 2))
    return quat_mul(qy, qx)


class Glb:
    """A glTF 2.0 binary being written: meshes of triangles that share no vertex, each with a colour per vertex, and nodes."""

    def __init__(self):
        self.bin = bytearray()
        self.doc = dict(asset=dict(version="2.0", generator="DualLayer dlmap export-area"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[],
                        materials=[dict(name="blockout", doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0.0, roughnessFactor=1.0))])

    def _view(self, data, target):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.doc["bufferViews"].append(dict(buffer=0, byteOffset=len(self.bin), byteLength=len(data), target=target))
        self.bin += data
        return len(self.doc["bufferViews"]) - 1

    def _accessor(self, array, with_bounds):
        a = np.ascontiguousarray(array, np.float32)
        acc = dict(bufferView=self._view(a.tobytes(), 34962), componentType=5126, count=int(len(a)), type="VEC%d" % a.shape[1])
        if with_bounds:
            acc["min"] = [float(v) for v in a.min(axis=0)]
            acc["max"] = [float(v) for v in a.max(axis=0)]
        self.doc["accessors"].append(acc)
        return len(self.doc["accessors"]) - 1

    def add_mesh(self, name, tris, colours):
        """A node and mesh `name` of triangles (n, 3, 3) in glTF coordinates, a linear colour (n, 3) for each triangle."""
        pos = np.asarray(tris, np.float32).reshape(-1, 3)
        col = np.repeat(np.asarray(colours, np.float32), 3, axis=0)
        prim = dict(attributes=dict(POSITION=self._accessor(pos, True), COLOR_0=self._accessor(col, False)), material=0, mode=4)
        self.doc["meshes"].append(dict(name=name, primitives=[prim]))
        self._node(dict(name=name, mesh=len(self.doc["meshes"]) - 1))

    def add_camera(self, name, at, rotation, yfov=math.radians(60.0)):
        self.doc.setdefault("cameras", []).append(dict(name=name, type="perspective", perspective=dict(yfov=yfov, znear=0.1, zfar=1000.0, aspectRatio=16 / 9)))
        self._node(dict(name=name, camera=len(self.doc["cameras"]) - 1, translation=[float(v) for v in at], rotation=[float(v) for v in rotation]))

    def _node(self, node):
        self.doc["nodes"].append(node)
        self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"]) - 1)

    def bytes(self):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.doc["buffers"] = [dict(byteLength=len(self.bin))]
        js = json.dumps(self.doc, separators=(",", ":")).encode("utf-8")
        js += b" " * (-len(js) % 4)
        body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(self.bin), 0x004E4942) + bytes(self.bin)
        return struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body


def export(town, x0, y0, x1, y1):
    """The .glb (bytes) of the area x0..x1, y0..y1 of the island (metres, its own axes: y is the game's z) of a dlt.TownFile, and a summary {mesh name: triangles}."""
    glb = Glb()
    summary = {}
    tris = np.concatenate(town.tris)
    heads = np.concatenate(town.heads)
    mid = tris.mean(axis=1)
    inside = (mid[:, 0] >= x0) & (mid[:, 0] <= x1) & (mid[:, 2] >= y0) & (mid[:, 2] <= y1)
    colour_a = np.array([linear(m[1]) for m in town.materials], np.float32)
    names = [m[0] for m in town.materials]
    ground = np.array([n == "ground" for n in names])[heads[:, 2]]
    rock = np.array([n.startswith("rock ") for n in names])[heads[:, 2]]
    steep = np.array([n == "ground rock" for n in names])[heads[:, 2]]     # the ground the art draws as rock (town make_town)
    for own, oname in ((ground & ~steep, "ground"), (steep, "steep"), (rock, "rock")):   # what the art draws (spec.ART ground): meshes of their own
        for moment in sorted(POLYGON_MASKS):
            pick = inside & own & (heads[:, 1] == COLLIDER) & (heads[:, 0] == moment)
            if pick.any():
                name = "%s_%s" % (oname, moment_name(moment))
                glb.add_mesh(name, to_gltf(tris[pick]), colour_a[heads[pick, 2]])
                summary[name] = int(pick.sum())
    for kind, kname in KIND_NAMES.items():
        for moment in sorted(POLYGON_MASKS):
            pick = inside & (heads[:, 1] == kind) & (heads[:, 0] == moment) & ~((kind == COLLIDER) & (ground | steep | rock))
            if pick.any():
                name = "%s_%s" % (kname, moment_name(moment))
                glb.add_mesh(name, to_gltf(tris[pick]), colour_a[heads[pick, 2]])
                summary[name] = int(pick.sum())
    way_colour = linear((0.95, 0.85, 0.30))
    for name, _kind, width, points in town.streets:
        p = np.asarray(points, np.float32)
        near = (p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 2] >= y0) & (p[:, 2] <= y1)
        if near.sum() < 2:
            continue
        idx = np.where(near)[0]
        r = ribbon(p[idx.min(): idx.max() + 1], width)
        if len(r):
            glb.add_mesh("way_" + name, to_gltf(r), np.tile(way_colour, (len(r), 1)))
            summary["way_" + name] = int(len(r))
    sx, sy, sz = town.spawn
    glb.add_camera("first_frame", to_gltf((sx, sy + EYE, sz)), camera_rotation(town.yaw, town.pitch))
    return glb.bytes(), summary

