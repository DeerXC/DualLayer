"""The pieces of hand-made art in the town (docs/SLICE.md, phase 2): each `.glb` of spec.ART, written by tools/art/export.py, read without Blender (NumPy and the
JSON of glTF) into triangles of the island with their colour, role and moments. The plan's solids of what a piece replaces stay as colliders (world.objects);
these triangles are drawn only (overlay).

glTF is y up and right-handed; Blender wrote the island's (x, y, z) as (x, z, -y), so the island's point is (x, -z, y) of the file. A node's moments are its
extras' "moment" (A, B or AB), a material's colour its extras' "albedo" (sRGB); the role of a material, which the game's painting goes by (Town.h Painted),
comes from its name in the kit (art/harbour_west/kit.py).
"""
import json
import struct

import numpy as np

import dlt
from island import mesh as M

# the role of a material of the kit, by the start of its name (the first that matches)
ROLE_OF = (("wash", "plaster"), ("base", "plaster"), ("tile", "roof"), ("roof", "roof"), ("pot", "roof"), ("step", "stone"), ("stone", "stone"),
           ("paint", "shutter"), ("casing", "shutter"), ("shutter", "shutter"), ("glass", "glass"), ("lamp_glass", "lit"),
           ("iron", "iron"), ("door", "wood"), ("store_door", "wood"), ("crate", "wood"), ("bench", "wood"), ("trunk", "wood"),
           ("awning", "cloth"), ("cloth", "cloth"), ("rope", "cloth"), ("net", "cloth"), ("float", "cloth"),
           ("leaf", "foliage"), ("geranium", "foliage"), ("bougainvillea", "foliage"))
MOMENTS = {"A": dlt.A, "B": dlt.B, "AB": dlt.BOTH}
COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
TYPES = {5121: "<u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


class ArtError(ValueError):
    """A piece of art that the cooker refuses."""


def role_of(name):
    for start, role in sorted(ROLE_OF, key=lambda r: -len(r[0])):     # the longest start first: lamp_glass before glass, store_door before door
        if name.startswith(start):
            return role
    raise ArtError("a material with no role: %s" % name)


def read_glb(path):
    """(json, binary chunk) of a .glb file."""
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise ArtError("%s is not a glTF 2 binary" % path)
    n, kind = struct.unpack_from("<I4s", data, 12)
    js = json.loads(data[20:20 + n])
    m, kind2 = struct.unpack_from("<I4s", data, 20 + n)
    if kind != b"JSON" or kind2 != b"BIN\0":
        raise ArtError("%s: chunks out of order" % path)
    return js, data[28 + n:28 + n + m]


def accessor(js, binary, index):
    """The values of an accessor as an array (count, components)."""
    a = js["accessors"][index]
    view = js["bufferViews"][a["bufferView"]]
    comp = COMPONENTS[a["type"]]
    dtype = np.dtype(TYPES[a["componentType"]])
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = view.get("byteStride", comp * dtype.itemsize)
    if stride != comp * dtype.itemsize:
        raise ArtError("an interleaved buffer view")
    return np.frombuffer(binary, dtype, a["count"] * comp, start).reshape(a["count"], comp)


def piece(path):
    """(triangles (n, 3, 3) in the island, colours (n, 3) sRGB, role ids (n,), moments (n,)) of one .glb."""
    js, binary = read_glb(path)
    mats = js.get("materials", [])
    V, C, R, W = [], [], [], []
    for node in js["nodes"]:
        if "mesh" not in node:
            continue
        if any(k in node for k in ("matrix", "rotation", "scale")) or any(abs(v) > 1e-6 for v in node.get("translation", (0, 0, 0))):
            raise ArtError("node %s is moved: the exporter bakes the transforms" % node.get("name"))
        moment = MOMENTS.get(node.get("extras", {}).get("moment"))
        if moment is None:
            raise ArtError("node %s has no moment" % node.get("name"))
        for prim in js["meshes"][node["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                raise ArtError("node %s: not triangles" % node.get("name"))
            mat = mats[prim["material"]]
            albedo = mat.get("extras", {}).get("albedo")
            if albedo is None or len(albedo) != 3:
                raise ArtError("material %s has no albedo" % mat.get("name"))
            p = accessor(js, binary, prim["attributes"]["POSITION"]).astype(np.float64)
            idx = accessor(js, binary, prim["indices"]).reshape(-1, 3)
            tris = p[idx][..., [0, 2, 1]] * np.array([1.0, -1.0, 1.0])
            n = len(tris)
            V.append(tris); C.append(np.broadcast_to(np.asarray(albedo, float), (n, 3)))
            R.append(np.full(n, M.ROLE_ID[role_of(mat["name"])], np.uint8)); W.append(np.full(n, moment, np.uint8))
    if not V:
        raise ArtError("%s has no meshes" % path)
    return np.concatenate(V), np.concatenate(C), np.concatenate(R), np.concatenate(W)
