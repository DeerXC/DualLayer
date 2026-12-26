"""wear.py - clothes made outside VRoid put on a cooked figure (cook.py, [wear] of the look; docs/DESIGN.md 6.7).

A garment comes as a file of arrays (.npz), made in Blender over the same body at rest: for each part NAME of `parts`
    NAME_positions, NAME_normals (n, 3)   metres in the game's axes
    NAME_uvs (n, 2)                       of a picture of its own, no two places of the cloth on one texel
    NAME_kind (n)                         which of `colours` the cloth is there
    NAME_weights (n, m), NAME_joints (m)  the share of each joint, and the joints' names in the figure
    NAME_triangles (t, 3)                 clockwise in front
and `gone` (g, 3), the middles of the body's triangles that no pose shows. Those are taken away: skin under cloth is never
seen, and what is not there cannot come through it. The materials named in `off` are the clothes it replaces.
Each part becomes a material Wear + NAME with the toon values of the material `like`, so a [[cast]] can draw its folds.
"""
import dataclasses
import io

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

import cast
from carry import quantized

SAME = 2e-4                         # metres: a triangle of the body is one of `gone` if its middle lies this near


@dataclasses.dataclass(frozen=True)
class Wear:
    """The table [wear] of a look."""
    file: str                       # from the project root
    parts: list                     # the names of the parts in it
    off: list                       # parts of the names of the materials that are taken off
    like: str                       # a part of the name of the material whose toon values the cloth takes
    colours: list                   # sRGB 0 .. 255, by kind
    shade: list                     # linear, what is left of the colour in the shade
    size: int = 2048                # texels of a part's picture
    grain: float = 0.02             # how far the weave moves the colour


def drop(cooked, keep):
    """Leaves only the triangles `keep` (a mask); a part without triangles goes, its material stays."""
    tri = cooked["indices"].reshape(-1, 3)
    parts, runs, first = [], [], 0
    for part in cooked["parts"]:
        run = np.arange(part["first"] // 3, (part["first"] + part["count"]) // 3)
        run = run[keep[run]]
        if len(run):
            parts.append({**part, "first": first, "count": 3 * len(run)})
            runs.append(tri[run])
            first += 3 * len(run)
    cooked["parts"] = parts
    cooked["indices"] = np.concatenate(runs).reshape(-1)


def undress(cooked, off, gone):
    """Takes off the materials `off` and the body's triangles whose middles are `gone`; the number of the latter."""
    tri = cooked["indices"].reshape(-1, 3)
    of = np.zeros(len(tri), int)
    for part in cooked["parts"]:
        of[part["first"] // 3:(part["first"] + part["count"]) // 3] = part["material"]
    names = [m["name"] for m in cooked["materials"]]
    for name in off:
        if not any(name in n for n in names):
            raise ValueError("[wear] off: no material is named *%s*" % name)
    worn = np.array([any(name in n for name in off) for n in names])[of]
    body = np.array([m["body"] for m in cooked["materials"]])[of]
    far, _ = cKDTree(gone).query(cooked["positions"][tri].mean(1))
    under = body & (far < SAME)
    drop(cooked, ~worn & ~under)
    return int(under.sum())


def dye(uvs, tri, kind, colours, size, grain):
    """The picture of a part: each place in the colour of its kind, with a fine weave."""
    texture = np.zeros((size, size, 3))
    used = np.zeros((size, size), bool)
    palette = np.asarray(colours, float)
    for r, c, v in cast.raster(uvs[tri] * size, palette[kind[tri]], (size, size)):
        texture[r, c] = v
        used[r, c] = True
    for _ in range(4):                                              # past the edges, for the texture's filter
        for axis in (0, 1):
            for step in (-1, 1):
                there = np.roll(used, step, axis) & ~used
                texture[there] = np.roll(texture, step, axis)[there]
                used |= there
    y, x = np.mgrid[0:size, 0:size]
    weave = 1 + grain * (((x + y) // 2 % 2) - 0.5) + grain * np.random.default_rng(3).normal(0, 0.4, (size, size))
    data = io.BytesIO()
    Image.fromarray(np.clip(texture * weave[..., None], 0, 255).astype(np.uint8)).save(data, "PNG")
    return data.getvalue()


def add(cooked, images, wear, root):
    """Puts the garment on the figure; returns the lines to print."""
    import cook
    made = np.load(root / wear.file)
    like = next((m for m in cooked["materials"] if wear.like in m["name"]), None)
    if like is None:
        raise ValueError("[wear] like: no material is named *%s*" % wear.like)
    toon = {**like["toon"], "shade": [float(v) for v in wear.shade], "normal_image": -1, "emissive_image": -1,
            "emissive": [0.0, 0.0, 0.0], "matcap_image": -1, "matcap": [0.0, 0.0, 0.0], "outline_image": -1, "mask_image": -1}
    lines = ["%d triangles of the body under the cloth taken away" % undress(cooked, wear.off, made["gone"])]
    slot = {j["name"]: k for k, j in enumerate(cooked["joints"])}
    for name in wear.parts:
        take = {key: made["%s_%s" % (name, key)] for key in ("positions", "normals", "uvs", "kind", "weights", "joints", "triangles")}
        bears = take["weights"].max(0) > 0
        take["joints"], take["weights"] = take["joints"][bears], take["weights"][:, bears]
        missing = [str(j) for j in take["joints"] if str(j) not in slot]
        if missing:
            raise ValueError("[wear] %s: the figure has no joint %s" % (name, ", ".join(missing)))
        shares = np.zeros((len(take["positions"]), len(slot)))
        shares[:, [slot[str(j)] for j in take["joints"]]] = take["weights"]
        ids, weights = quantized(shares)
        n = take["normals"] / np.maximum(np.linalg.norm(take["normals"], axis=1, keepdims=True), 1e-9)
        index = take["triangles"].reshape(-1).astype(np.uint32)
        cooked["parts"].append({"material": len(cooked["materials"]), "first": len(cooked["indices"]), "count": len(index)})
        cooked["indices"] = np.concatenate((cooked["indices"], index + np.uint32(len(cooked["positions"]))))
        more = {"positions": take["positions"], "normals": n, "uvs": take["uvs"], "joint_ids": ids, "weights": weights,
                "tangents": cook.tangents(take["positions"], n, take["uvs"], index)}
        for key, rows in more.items():
            cooked[key] = np.concatenate((cooked[key], rows.astype(cooked[key].dtype)))
        images.append((dye(take["uvs"], take["triangles"], take["kind"], wear.colours, wear.size, wear.grain), "png"))
        cooked["materials"].append({"name": "Wear" + name, "image": len(images) - 1, "factor": [1.0, 1.0, 1.0, 1.0],
                                    "alpha": cook.OPAQUE, "cutoff": 0.5, "double": False, "shading": cook.CHARACTER,
                                    "toon": {**toon, "shade_image": len(images) - 1}, "body": False})
        lines.append("%s: %d triangles" % (name, len(index) // 3))
    return lines


def take_in(cooked, tables):
    """[[take_in]] of the look: a garment a size smaller over the legs. By height (`at`: [metres up, width, depth], linear between)
    the outer half of each leg's width beyond `axis` and its depth front to back are scaled as a whole, so folds and turn-ups keep
    their shape; a pull of each point toward the skin would crush them. The body's skin between the heights `hides` goes: the cloth
    is all round it there, and a bent thigh would come through."""
    for table in tables:
        ids = [np.arange(p["first"], p["first"] + p["count"]) for p in cooked["parts"] if table["cloth"] in cooked["materials"][p["material"]]["name"]]
        if not ids:
            raise ValueError("[[take_in]]: no material is named *%s*" % table["cloth"])
        used = np.unique(cooked["indices"][np.concatenate(ids)])
        up, width, depth = np.array(sorted(table["at"]), float).T
        place = cooked["positions"][used].astype(float)
        w, d = np.interp(place[:, 1], up, width), np.interp(place[:, 1], up, depth)
        outer = np.maximum(np.abs(place[:, 0]) - table["axis"], 0.0)
        normal = cooked["normals"][used].astype(float) / np.stack((np.where(outer > 0, w, 1.0), np.ones(len(w)), d), 1)
        place[:, 0] -= np.sign(place[:, 0]) * outer * (1 - w)
        place[:, 2] *= d
        cooked["positions"][used] = place
        cooked["normals"][used] = normal / np.linalg.norm(normal, axis=1, keepdims=True)
        low, high = table["hides"]
        body = np.zeros(len(cooked["indices"]) // 3, bool)
        for part in cooked["parts"]:
            body[part["first"] // 3:(part["first"] + part["count"]) // 3] = cooked["materials"][part["material"]]["body"]
        corner = cooked["positions"][cooked["indices"].reshape(-1, 3)]
        inside = ((corner[..., 1] > low) & (corner[..., 1] < high) & (np.abs(corner[..., 0]) < 0.2)).all(1)
        drop(cooked, ~(body & inside))


def redye(cooked, images, tables):
    """[[dye]] of the look: the picture of the materials whose name holds `cloth` in one `colour` (sRGB), its own light and dark
    kept by the share `detail`; a seam of another colour goes with it."""
    for table in tables:
        named = [m for m in cooked["materials"] if table["cloth"] in m["name"]]
        if not named:
            raise ValueError("[[dye]]: no material is named *%s*" % table["cloth"])
        for index in sorted({m["image"] for m in named}):
            old = cast.picture(images, index).astype(float)
            light = old[..., :3] @ (0.2126, 0.7152, 0.0722)
            seen = old[..., 3] > 127
            middle = max(float(np.median(light[seen])), 1.0)
            step = np.clip((light - middle) / 255.0, -0.12, 0.05) * table["detail"]
            new = np.dstack((np.clip(np.asarray(table["colour"], float) * (1 + 6 * step[..., None]), 0, 255), old[..., 3]))
            data = io.BytesIO()
            Image.fromarray(new.astype(np.uint8)).save(data, "PNG")
            images[index] = (data.getvalue(), "png")
