"""The plants of the town file (DESIGN 6.13): the prototypes made in Blender (art/plants/look.py, art/plants_baked/plants.glb) and the plants of the island (t['plants'],
island/parts/planting.py) as instances of them. The game keeps one mesh for each prototype and draws every plant from it (src/render/Plants.h).
"""
from pathlib import Path

import numpy as np

import dlt
from island import land as L, mesh as M

from . import art

BAKED = Path(__file__).resolve().parents[3] / "art" / "plants_baked" / "plants.glb"
NO_PICTURE = (-1.0, -1.0)               # the place in the leaf picture of a corner that takes none (the wood and the core)


def prototypes(path=BAKED):
    """{name: (vertices (n, 10), triangles (m, 3), how many of them are solid)} of a plants.glb, in the island's axes: a vertex is its place, its normal, its place in
    the leaf picture, the sky it sees and whether it is a leaf (0: wood, 1: core or card). The solid triangles (wood, core) come first, the cards after them."""
    js, binary = art.read_glb(path)
    out = {}
    for node in js["nodes"]:
        prims = {js["materials"][p["material"]]["name"]: p for p in js["meshes"][node["mesh"]]["primitives"]}
        vertices, triangles, solid, first = [], [], 0, 0
        for part in ("wood", "core", "leaves"):
            if part not in prims:
                continue
            attrs = prims[part]["attributes"]
            place = art.accessor(js, binary, attrs["POSITION"]).astype(np.float64) @ art.TURN.T
            normal = art.accessor(js, binary, attrs["NORMAL"]).astype(np.float64) @ art.TURN.T
            picture = art.accessor(js, binary, attrs["TEXCOORD_0"]) if part == "leaves" else np.tile(NO_PICTURE, (len(place), 1))
            sky = art.accessor(js, binary, attrs["TEXCOORD_1"])[:, :1]
            vertices.append(np.concatenate([place, normal, picture, sky, np.full((len(place), 1), part != "wood", float)], axis=1))
            triangles.append(art.accessor(js, binary, prims[part]["indices"]).astype(np.int64).reshape(-1, 3) + first)
            first += len(place)
            solid += len(triangles[-1]) if part != "leaves" else 0
        out[node["name"]] = (np.concatenate(vertices), np.concatenate(triangles), solid)
    return out


def plants_of(out, mats, t):
    """The prototypes and the plants of the island into the town file `out`, in the game's axes (y up, so a turn about the vertical goes the other way)."""
    shapes = prototypes()
    index = {}
    for kind, k in L.PLANTS["kinds"].items():
        wood = int(mats.many([M.ROLE_ID["wood"]], [k["trunk"]["colour"] if k["trunk"] else (0.4, 0.3, 0.2)])[0])
        for i in range(k["shapes"]):
            v, tri, solid = shapes["%s_%d" % (kind, i + 1)]
            index[kind, i] = len(out.plant_shapes)
            v = np.concatenate([v[:, [0, 2, 1]], v[:, [3, 5, 4]], v[:, 6:]], axis=1)
            out.plant_shapes.append(("%s_%d" % (kind, i + 1), wood, v, tri[:, [0, 2, 1]], solid))       # y and z swapped: the triangles are wound the other way
    greens = mats.many([M.ROLE_ID["foliage"]] * len(t["plants"]), [L.PLANTS["kinds"][p.kind]["tints"][p.tint] for p in t["plants"]], step=1.0 / 255) if t["plants"] else []
    for p, green in zip(t["plants"], greens):
        out.plants.append((index[p.kind, p.shape], dlt.ALL_STATES, int(green), (p.x, p.z, p.y), -p.yaw, p.size))
