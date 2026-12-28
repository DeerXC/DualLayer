"""The pieces of hand-made art in the town (docs/ARCHITECTURE.md, Hand-made art): each `.glb` in the folder of an area of spec.ART (its `baked`), written by
tools/art/export.py with the occlusion map of that piece beside it (PIECE_ao.png), read without Blender (NumPy and the JSON of glTF) into indexed meshes of
the island with their own normals, the texture coordinates of their occlusion map, a colour and a role. The plan's solids of what an area replaces
stay as colliders (world.objects); these meshes are drawn only (the town file's art section).

The town has one occlusion map (Town.h kArtMap): `atlas` packs the maps of every piece into it, each a power of two square in a square of a power of two
(a quadtree: the largest first, each into the smallest free square it fits, split into four until it is its size, so nothing is wasted while the sides
add up), and moves each mapped mesh's coordinates into its square. Its side is held to spec.ART_MAP side: past it the build stops, as the next power of
two would take four times the memory; `budget` says how full the map is, printed with every build. Each map loses the grain of its bake first (`ungrain`).

glTF is y up and right-handed; Blender wrote the island's (x, y, z) as (x, z, -y), so the island's point is (x, -z, y) of the file (a turn, so the winding
is kept). A material's colour is its extras' "albedo" (sRGB) and its sides glTF's doubleSided; the
role of a material, which the game's painting goes by (Town.h Painted), comes from its name in the kit (art/harbour/kit.py).
"""
import json
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from . import png

from island import mesh as M
from island import spec

# the role of a material of the kit, by the start of its name (the first that matches)
ROLE_OF = (("wash", "plaster"), ("lining", "limewash"), ("indoor", "wood_in"), ("base", "plaster"), ("tile", "roof"), ("roof", "roof"), ("pot", "roof"), ("step", "stone"), ("stone", "stone"), ("rubble", "stone"), ("terrace", "stone"),
           ("paint", "shutter"), ("casing", "shutter"), ("shutter", "shutter"), ("trim", "trim"), ("glass", "glass"), ("lamp_glass", "lit"),
           ("iron", "iron"), ("door", "wood"), ("boards", "wood"), ("store_door", "wood"), ("crate", "wood"), ("timber", "wood"), ("heap_", "wood"), ("office_", "cloth"), ("bench", "wood"), ("trunk", "wood"),
           ("awning", "cloth"), ("cloth", "cloth"), ("rope", "cloth"), ("net", "cloth"), ("float", "cloth"),
           ("leaf", "foliage"), ("geranium", "flower"),
           ("ground", "grass"), ("rock", "rock"))                                         # ground that is art (the mound of the cellar): drawn as terrain (town art_ground), not as art
COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
TYPES = {5121: "<u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
GRAIN_ROWS = 128         # the rows `ungrain` takes at a time: what it works on stays in the processor's cache (twice as fast as a whole map at once)
RAMP = np.tile(np.rint(np.linspace(0.0, 255.0, 64)).astype(np.uint8), (64, 1))      # an occlusion map that is a ramp from black (left) to white: a mesh with a shade at each corner reads it (ramp_at)
TURN = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])     # the file's (x, y, z) to the island's: x, -z, y


class ArtError(ValueError):
    """A piece of art that the cooker refuses."""


class ArtMesh(NamedTuple):
    """One primitive of a piece: one material."""
    positions: np.ndarray    # (n, 3) the island's metres
    normals: np.ndarray      # (n, 3) unit, the island's axes
    uvs: np.ndarray          # (n, 2) in the occlusion map, 0..1, v down (glTF's and Direct3D's); zeros when not `mapped`
    indices: np.ndarray      # (m, 3) uint32, each triangle counter-clockwise seen from the side its normals face (glTF)
    albedo: tuple            # sRGB
    role: int                # island.mesh ROLE_ID
    both: bool               # drawn from both sides (a sheet: cloth, an awning)
    mapped: bool             # takes the occlusion map (a mesh without texture coordinates does not: leaves, louvres, iron)
    pane: bool = False       # the pane of a window: glass, or paint named for it (`paint_pane`, a window that never mirrors)
    states: int = 15         # the prop states that show it (dlt.ALL_STATES); the ferry's are one each


def ramp_at(value):
    """Where on RAMP the value 0 .. 1 lies: from the middle of its first texel to the middle of its last."""
    side = RAMP.shape[1]
    return (0.5 + np.clip(value, 0.0, 1.0) * (side - 1)) / side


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
                               albedo=tuple(float(c) for c in albedo), role=M.ROLE_ID[role_of(mat["name"])],
                               both=bool(mat.get("doubleSided", False)), mapped=mapped,
                               pane=mat["name"].startswith("glass") or "_pane" in mat["name"]))
    if not out:
        raise ArtError("%s has no meshes" % path)
    return out


def marks(folder):
    """The plants that the art of a folder stands in its pots and on its walls (kit.Builder plant): (kind, the front it belongs to, x, y, z, the turn about the vertical, size)."""
    out = []
    for path in sorted(Path(folder).glob("*.glb")):
        for node in read_glb(path)[0]["nodes"]:
            e = node.get("extras", {})
            if "plant" in e:
                out.append((e["plant"], e["front"], *map(float, e["place"]), float(e["size"])))
    return out


def window_meshes(mesh, join):
    """A mesh of glass as one mesh a window: its pieces (triangles joined by a shared corner), and pieces whose centres lie within `join` metres of one another
    (the two leaves of an open window, the glass seen from outside and from inside) as one. Any other mesh is returned as it is, alone in a list."""
    if mesh.role != M.ROLE_ID["glass"]:
        return [mesh]
    _corners, corner = np.unique(np.rint(mesh.positions * 1000.0).astype(np.int64), axis=0, return_inverse=True)   # a corner: one place to the millimetre
    corner = corner.reshape(-1)
    tri = corner[mesh.indices]
    edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]])
    n = corner.max() + 1
    _k, piece_of_corner = connected_components(coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(n, n)), directed=False)
    piece = piece_of_corner[tri[:, 0]]                                                     # the piece of each triangle
    count = piece.max() + 1
    centres = np.array([mesh.positions[np.unique(mesh.indices[piece == p])].mean(axis=0) for p in range(count)])
    pairs = cKDTree(centres).query_pairs(join, output_type="ndarray")
    _w, window = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(count, count)), directed=False)
    out = []
    for w in range(window.max() + 1):
        used, local = np.unique(mesh.indices[window[piece] == w], return_inverse=True)
        out.append(mesh._replace(positions=mesh.positions[used], normals=mesh.normals[used], uvs=mesh.uvs[used],
                                 indices=local.reshape(-1, 3).astype(np.uint32)))
    return out


def night_glass(name, meshes):
    """For each of the meshes of piece `name`: whether it is glass that glows at the storm night (spec.WINDOWS night): every window of the piece, or the one
    nearest the point given for it."""
    glass = [m.role == M.ROLE_ID["glass"] for m in meshes]
    if name not in spec.WINDOWS["night"]:
        return [False] * len(meshes)
    point = spec.WINDOWS["night"][name]
    if point is None:
        return glass
    far = [np.linalg.norm(m.positions.mean(axis=0) - np.asarray(point)) if g else np.inf for m, g in zip(meshes, glass)]
    nearest = int(np.argmin(far))
    return [i == nearest for i in range(len(meshes))]


def baked(folder):
    """The pieces of an area: [(name, meshes, path of its map or None)], in the order of their names. A piece with a mapped mesh has its map."""
    out = []
    for glb in sorted(Path(folder).glob("*.glb")):
        meshes = piece(glb)
        ao = glb.with_name(glb.stem + "_ao.png")
        if any(m.mapped for m in meshes) and not ao.is_file():
            raise ArtError("%s has meshes that take the occlusion map, and no %s" % (glb, ao.name))
        out.append((glb.stem, meshes, ao if ao.is_file() else None))
    if not out:
        raise ArtError("%s has no pieces (tools/art/export.py writes them)" % folder)
    return out


def pack(sides, limit=None):
    """Places squares of power-of-two `sides` in one map: ((its width, its height), [(x, y) of each, in pixels from the top left]). The map is a square, or the
    upper half of one where the lower stays empty. A side over `limit` is refused."""
    order = sorted(range(len(sides)), key=lambda k: -sides[k])
    total = 1
    while total * total < sum(s * s for s in sides) or total < max(sides, default=1):
        total *= 2
    if limit is not None and total > limit:
        raise ArtError("the occlusion maps of the pieces (%d pixels) need a map of %d a side, over the budget of %d (spec.ART_MAP side): bake some pieces at a "
                       "coarser texel (texel_of), or compress the map" % (sum(s * s for s in sides), total, limit))
    free = [(0, 0, total)]
    at = [None] * len(sides)
    for k in order:
        s = sides[k]
        if s & (s - 1):
            raise ArtError("a map of %d pixels is not a power of two" % s)
        fits = [f for f in free if f[2] >= s]
        x, y, size = min(fits, key=lambda f: f[2])          # (sorted largest first, a square that fits is always free: the areas add up to the total)
        free.remove((x, y, size))
        while size > s:
            size //= 2
            free += [(x + size, y, size), (x, y + size, size), (x + size, y + size, size)]
        at[k] = (x, y)
    high = total // 2 if all(y + s <= total // 2 for (_x, y), s in zip(at, sides)) else total
    return (total, high), at


def budget(sides):
    """The town's map for pieces' maps of `sides`: (its width, its height, the part of it they fill, its megabytes on the GPU as BC4, half a byte a texel, with its
    mips (a third more); town/dds.py)."""
    (wide, high), _at = pack(sides)
    return wide, high, sum(s * s for s in sides) / float(wide * high), wide * high * 0.5 * 4 / 3 / 2 ** 20


def ungrain(grey, reach, tone):
    """The occlusion map `grey` without the grain of its bake (docs/ARCHITECTURE.md, Occlusion), its edges kept: a bilateral filter. Each texel becomes a
    mean of the texels within `reach` of it, each weighed by how near it is and by how near its value is (`tone`, in steps of 255: how far apart two
    values are still taken for one surface). Grain is small steps, so it is averaged away; an edge of the art, a contact, and the next island of the
    map two texels off are big steps, so their weight is near nothing."""
    wide = np.pad(grey, reach, mode="edge").astype(np.float32)
    h, w = grey.shape
    near = [(dy, dx) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1) if dx * dx + dy * dy <= reach * reach]
    out = np.empty_like(grey)
    for y in range(0, h, GRAIN_ROWS):
        n = min(GRAIN_ROWS, h - y)
        here = wide[reach + y:reach + y + n, reach:reach + w]
        total = np.zeros((n, w), np.float32)
        weight = np.zeros((n, w), np.float32)
        for dy, dx in near:
            there = wide[reach + y + dy:reach + y + dy + n, reach + dx:reach + dx + w]
            far = (dy * dy + dx * dx) / (reach / 2.0) ** 2                        # both distances in their own deviations; the reach is two of them
            step = (there - here) * np.float32(1.0 / tone)
            k = np.exp(np.float32(-0.5) * (step * step + np.float32(far)))
            total += k * there
            weight += k
        out[y:y + n] = np.rint(total / weight)
    return out


def atlas(pieces):
    """The town's one occlusion map of `pieces` (from `baked`, of every area): (grey rows, the meshes with their coordinates moved into it)."""
    names = [name for name, _meshes, _ao in pieces]
    if len(set(names)) < len(names):
        raise ArtError("two pieces of art have one name: %s" % sorted({n for n in names if names.count(n) > 1}))
    grain = spec.ART_MAP["grain"]
    named = [(name, meshes, ao) for name, meshes, ao in pieces if ao is not None]
    with ThreadPoolExecutor() as pool:                                          # a map a thread: NumPy leaves Python's lock while it works
        greys = list(pool.map(lambda p: ungrain(png.read_grey(p[2]), grain["reach"], grain["tone"]), named))
    maps = [(name, meshes, grey) for (name, meshes, _ao), grey in zip(named, greys)]
    for name, _m, grey in maps:
        if grey.shape[0] != grey.shape[1]:
            raise ArtError("the map of %s is not square" % name)
    (wide, high), at = pack([grey.shape[0] for _n, _m, grey in maps], spec.ART_MAP["side"])
    rows = np.full((high, wide), 255, np.uint8)                               # white: no occlusion where no piece is
    moved = {}
    for (name, meshes, grey), (x, y) in zip(maps, at):
        s = grey.shape[0]
        rows[y:y + s, x:x + s] = grey
        moved[name] = [m._replace(uvs=((np.array([x, y], np.float64) + m.uvs.astype(np.float64) * s) / np.array([wide, high], np.float64)).astype(np.float32)) if m.mapped else m
                       for m in meshes]
    out = [m for name, meshes, _ao in pieces for m in moved.get(name, meshes)]
    return rows, out
