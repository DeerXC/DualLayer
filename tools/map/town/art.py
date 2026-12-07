"""The pieces of hand-made art in the town (docs/SLICE.md, phases 2 and 3): each `.glb` of spec.ART, written by tools/art/export.py, read without Blender (NumPy
and the JSON of glTF) into indexed meshes of the island with their own normals, the texture coordinates of their occlusion map, a colour, a role and
moments. The plan's solids of what a piece replaces stay as colliders (world.objects); these meshes are drawn only (the town file's art section).

glTF is y up and right-handed; Blender wrote the island's (x, y, z) as (x, z, -y), so the island's point is (x, -z, y) of the file (a turn, so the winding
is kept). A node's moments are its extras' "moment" (A, B or AB), a material's colour its extras' "albedo" (sRGB) and its sides glTF's doubleSided; the
role of a material, which the game's painting goes by (Town.h Painted), comes from its name in the kit (art/harbour/kit.py).
"""
import json
import struct
from typing import NamedTuple

import numpy as np

import dlt
from island import mesh as M

# the role of a material of the kit, by the start of its name (the first that matches)
ROLE_OF = (("wash", "plaster"), ("base", "plaster"), ("tile", "roof"), ("roof", "roof"), ("pot", "roof"), ("step", "stone"), ("stone", "stone"), ("rubble", "stone"), ("terrace", "stone"),
           ("paint", "shutter"), ("casing", "shutter"), ("shutter", "shutter"), ("glass", "glass"), ("lamp_glass", "lit"),
           ("iron", "iron"), ("door", "wood"), ("store_door", "wood"), ("crate", "wood"), ("timber", "wood"), ("heap_", "wood"), ("office_", "cloth"), ("bench", "wood"), ("trunk", "wood"),
           ("awning", "cloth"), ("cloth", "cloth"), ("rope", "cloth"), ("net", "cloth"), ("float", "cloth"),
           ("leaf", "foliage"), ("geranium", "foliage"), ("bougainvillea", "foliage"))
MOMENTS = {"A": dlt.A, "B": dlt.B, "AB": dlt.BOTH}
COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
TYPES = {5121: "<u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
TURN = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])     # the file's (x, y, z) to the island's: x, -z, y


class ArtError(ValueError):
    """A piece of art that the cooker refuses."""


class ArtMesh(NamedTuple):
    """One primitive of a piece: one material, one moment."""
    positions: np.ndarray    # (n, 3) the island's metres
    normals: np.ndarray      # (n, 3) unit, the island's axes
    uvs: np.ndarray          # (n, 2) in the occlusion map, 0..1, v down (glTF's and Direct3D's); zeros when not `mapped`
    indices: np.ndarray      # (m, 3) uint32, each triangle counter-clockwise seen from the side its normals face (glTF)
    albedo: tuple            # sRGB
    role: int                # island.mesh ROLE_ID
    moment: int              # dlt.A, dlt.B or dlt.BOTH
    both: bool               # drawn from both sides (a sheet: cloth, an awning)
    mapped: bool             # takes the occlusion map (a mesh without texture coordinates does not: leaves, louvres, iron)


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
    """The ArtMesh list of one .glb."""
    js, binary = read_glb(path)
    mats = js.get("materials", [])
    out = []
    for node in js["nodes"]:
        if "mesh" not in node:
            continue
        name = node.get("name")
        if any(k in node for k in ("matrix", "rotation", "scale")) or any(abs(v) > 1e-6 for v in node.get("translation", (0, 0, 0))):
            raise ArtError("node %s is moved: the exporter bakes the transforms" % name)
        moment = MOMENTS.get(node.get("extras", {}).get("moment"))
        if moment is None:
            raise ArtError("node %s has no moment" % name)
        for prim in js["meshes"][node["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                raise ArtError("node %s: not triangles" % name)
            attrs = prim["attributes"]
            if "NORMAL" not in attrs:
                raise ArtError("node %s: no normals (export it again)" % name)
            mat = mats[prim["material"]]
            albedo = mat.get("extras", {}).get("albedo")
            if albedo is None or len(albedo) != 3:
                raise ArtError("material %s has no albedo" % mat.get("name"))
            positions = accessor(js, binary, attrs["POSITION"]).astype(np.float64) @ TURN.T
            mapped = "TEXCOORD_0" in attrs
            uv = accessor(js, binary, attrs["TEXCOORD_0"]).astype(np.float32) if mapped else np.zeros((len(positions), 2), np.float32)
            if uv.min() < -1e-4 or uv.max() > 1 + 1e-4:
                raise ArtError("node %s: occlusion coordinates outside the map" % name)
            normals = accessor(js, binary, attrs["NORMAL"]).astype(np.float64) @ TURN.T
            out.append(ArtMesh(positions=positions,
                               normals=normals / np.linalg.norm(normals, axis=1, keepdims=True),
                               uvs=np.clip(uv, 0.0, 1.0),
                               indices=accessor(js, binary, prim["indices"]).astype(np.uint32).reshape(-1, 3),
                               albedo=tuple(float(c) for c in albedo), role=M.ROLE_ID[role_of(mat["name"])], moment=moment,
                               both=bool(mat.get("doubleSided", False)), mapped=mapped))
    if not out:
        raise ArtError("%s has no meshes" % path)
    return out
