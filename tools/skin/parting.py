"""parting.py - a part of a cooked character cut in two at a height (docs/DESIGN.md 6.7).

VRoid draws some things on one mesh that need to be apart in the game: the skirt of a dress, which hangs from the legs while
the bodice does not, and the socks, which it paints on the skin, so that they took the skin's colour in the shade.
A triangle that the height crosses is cut along it. The new corners lie on its edges, and everything a corner has (place,
uv, the joints' weights) is taken from the edge's two ends by the same share, so the surface stays where it was.
"""
import copy

import numpy as np

from carry import quantized


def part_of(cooked, name):
    """The one part whose material's name holds `name`."""
    found = [p for p in cooked["parts"] if name in cooked["materials"][p["material"]]["name"]]
    if len(found) != 1:
        raise ValueError("%d parts have a material named *%s*, not one" % (len(found), name))
    return found[0]


def drop(cooked, vertices):
    """Takes `vertices` out of the arrays; the triangles and the expressions are numbered anew."""
    keep = np.ones(len(cooked["positions"]), bool)
    keep[vertices] = False
    number = np.cumsum(keep) - 1
    for key in ("positions", "normals", "uvs", "joint_ids", "weights", "tangents"):
        cooked[key] = cooked[key][keep]
    cooked["indices"] = number[cooked["indices"]].astype(np.uint32)
    for e in cooked["expressions"]:
        e["moves"] = [(int(number[v]), d) for v, d in e["moves"] if keep[v]]


def between(cooked, ends, share):
    """Vertices on the edges `ends` (n, 2), `share` of the way from the first end to the second: a value for each array."""
    a, b, t = ends[:, 0], ends[:, 1], share[:, None]
    out = {key: cooked[key][a] * (1 - t) + cooked[key][b] * t for key in ("positions", "normals", "uvs", "tangents")}
    out["normals"] /= np.maximum(np.linalg.norm(out["normals"], axis=1), 1e-12)[:, None]
    out["tangents"][:, :3] /= np.maximum(np.linalg.norm(out["tangents"][:, :3], axis=1), 1e-12)[:, None]
    out["tangents"][:, 3] = cooked["tangents"][a, 3]
    dense = np.zeros((len(ends), len(cooked["joints"])))
    for end, part in ((a, 1 - share), (b, share)):
        for k in range(4):
            np.add.at(dense, (np.arange(len(ends)), cooked["joint_ids"][end, k]), part * cooked["weights"][end, k] / 255.0)
    out["joint_ids"], out["weights"] = quantized(dense)
    return out


def cut_triangles(triangles, height, y):
    """The triangles over `y` and those under it, and the edges the cut makes corners on: {(vertex, vertex): number}; the
    corners are numbered from len(height)."""
    over, under, edges = [], [], {}

    def corner(a, b):
        return len(height) + edges.setdefault((min(a, b), max(a, b)), len(edges))
    for tri in triangles.tolist():
        up = [height[v] >= y for v in tri]
        if all(up) or not any(up):
            (over if up[0] else under).append(tri)
            continue
        alone = [k for k in range(3) if up.count(up[k]) == 1][0]                     # the corner on its own side
        a, b, c = tri[alone], tri[(alone + 1) % 3], tri[(alone + 2) % 3]
        ab, ca = corner(a, b), corner(c, a)
        (over if up[alone] else under).append([a, ab, ca])
        (under if up[alone] else over).extend(([ab, b, c], [ab, c, ca]))
    return over, under, edges


def part_at(cooked, part, y, name, height=None):
    """Cuts `part` at the height `y` (metres, at rest; or where `height`, a number a vertex, is `y`). What lies under it becomes a part of its own, with vertices of its own
    and a copy of the material called `name`; that part."""
    span = slice(part["first"], part["first"] + part["count"])
    height = cooked["positions"][:, 1] if height is None else height
    over, under, edges = cut_triangles(cooked["indices"][span].reshape(-1, 3), height, y)
    if not over or not under:
        raise ValueError("the height %.3f does not cut the part" % y)
    ends = np.array(list(edges)).reshape(-1, 2)
    h = height[ends]
    more = between(cooked, ends, (y - h[:, 0]) / (h[:, 1] - h[:, 0]))
    for key, value in more.items():
        cooked[key] = np.concatenate((cooked[key], value.astype(cooked[key].dtype)))
    # the lower part gets copies of its own: its vertices are one run that no other part draws
    under = np.array(under)
    own, at = np.unique(under, return_inverse=True)
    first = len(cooked["positions"])
    for key in more:
        cooked[key] = np.concatenate((cooked[key], cooked[key][own]))
    source = cooked["materials"][part["material"]]
    cooked["materials"].append({**copy.deepcopy(source), "name": name, "body": False})
    lower = {"material": len(cooked["materials"]) - 1}
    runs, start = [], 0
    where = next(k for k, p in enumerate(cooked["parts"]) if p is part)
    cooked["parts"].insert(where + 1, lower)
    for p in cooked["parts"]:
        run = (np.array(over).ravel() if p is part else first + at.ravel() if p is lower
               else cooked["indices"][p["first"]:p["first"] + p["count"]])
        p["first"], p["count"] = start, len(run)
        start += len(run)
        runs.append(run)
    before = cooked["indices"][span]
    cooked["indices"] = np.concatenate(runs).astype(np.uint32)
    drop(cooked, np.setdiff1d(before, cooked["indices"]))
    return lower



def leave_out(cooked, part):
    """Takes `part` out of the character, with its vertices."""
    span = slice(part["first"], part["first"] + part["count"])
    gone = np.unique(cooked["indices"][span])
    cooked["indices"] = np.delete(cooked["indices"], np.arange(span.start, span.stop))
    cooked["parts"] = [p for p in cooked["parts"] if p is not part]
    for p in cooked["parts"]:
        if p["first"] > part["first"]:
            p["first"] -= part["count"]
    drop(cooked, np.setdiff1d(gone, cooked["indices"]))


CUFF = 0.045                        # metres down from the edge over which `swell` runs out: the foot has to stay in its shoe


def sew(cooked, on, under, name, swell=0.0, drop=False):
    """A [[part]] of the look: what of the material `on` lies under the height `under` gets a material called `name`, for a table of
    its own; `swell`: how far its edge stands off, metres, so painted cloth has a thickness; `drop`: it is
    taken away, a lining that hangs out under its coat."""
    part = part_at(cooked, part_of(cooked, on), under, name)
    if drop:
        leave_out(cooked, part)
        return
    v = np.unique(cooked["indices"][part["first"]:part["first"] + part["count"]])
    off = swell * np.clip(1 - (under - cooked["positions"][v, 1]) / CUFF, 0, 1)
    cooked["positions"][v] += off[:, None] * cooked["normals"][v] * (1, 0, 1)
