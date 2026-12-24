"""The plants of the town file (DESIGN 6.13): the prototypes made in Blender (art/plants/look.py, art/plants_baked/plants.glb) and the plants of the island (island/parts/planting.py) as instances of them. The game keeps one mesh for each prototype and draws every plant from it (src/render/Plants.h).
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
    the leaf picture, the sky it sees and what it is (0: wood, from 1: leaves, from 2: petals; look.py corner). The solid triangles (wood, core) come first, the cards after them."""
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
            sky, leaf = np.split(art.accessor(js, binary, attrs["TEXCOORD_1"]).astype(np.float64), 2, axis=1)
            vertices.append(np.concatenate([place, normal, picture, sky, 1.0 - leaf], axis=1))      # (the exporter turns the second coordinate over)
            triangles.append(art.accessor(js, binary, prims[part]["indices"]).astype(np.int64).reshape(-1, 3) + first)
            first += len(place)
            solid += len(triangles[-1]) if part != "leaves" else 0
        out[node["name"]] = (np.concatenate(vertices), np.concatenate(triangles), solid)
    return out


def plants_of(out, mats, plants):
    """The prototypes and `plants` (rows of island/parts/planting.py Plant) into the town file `out`, in the game's axes (y up, so a turn about the vertical goes the other way)."""
    shapes = prototypes()
    index = {}
    kinds = {**L.PLANTS["kinds"], **L.FLOWERS["kinds"]}
    for kind, k in kinds.items():
        trunk = k["trunk"]["colour"] if kind in L.PLANTS["kinds"] and k["trunk"] else k["trunk"] or (0.4, 0.3, 0.2)
        wood = int(mats.many([M.ROLE_ID["wood"]], [trunk])[0])
        for i in range(k["shapes"]):
            v, tri, solid = shapes["%s_%d" % (kind, i + 1)]
            index[kind, i] = len(out.plant_shapes)
            v = np.concatenate([v[:, [0, 2, 1]], v[:, [3, 5, 4]], v[:, 6:]], axis=1)
            out.plant_shapes.append(("%s_%d" % (kind, i + 1), wood, int(k.get("tied", False)), int(round(255 * k.get("pale", 0.0))), v, tri[:, [0, 2, 1]], solid))       # y and z swapped: the triangles are wound the other way
    greens = mats.many([M.ROLE_ID["foliage"]] * len(plants), [kinds[p.kind]["tints"][p.tint] for p in plants], step=1.0 / 255)
    coloured = [p for p in plants if kinds[p.kind].get("petals")]
    petals = dict(zip(map(id, coloured), mats.many([M.ROLE_ID["flower"]] * len(coloured), [kinds[p.kind]["petals"][p.petals] for p in coloured], step=1.0 / 255))) if coloured else {}
    for p, green in zip(plants, greens):
        out.plants.append((index[p.kind, p.shape], dlt.INTACT if p.intact else dlt.ALL_STATES, int(green), int(petals.get(id(p), green)), (p.x, p.z, p.y), -p.yaw, p.size))
