"""loose.py - cloth that hangs free of a garment, taken off the picture of it (cook.py, [[loose]] of the look; docs/DESIGN.md 6.7).

VRoid's blouse is one sheet: the collar's flap on the back and the ends of the neckerchief are painted on it. No
vertex of it can swing without the body's front or back swinging too. So each piece is laid as a sheet of its own over
its place on the blouse, wearing the blouse's own picture, and the picture under it is painted over with the cloth round it.

The sheet. Rows of points from where it is held to its free edge, each at a place of the blouse seen straight from the front or
the back, a little off it: `lift` metres at the first row and at the last. Its weights are the blouse's at that place, so where
it is held it moves as the blouse does.

The swing. A chain is one joint with a spring of one bone, from `top` down to `low`. Its share of a point grows from 0 at its
top to 1 at its low end, eased at both, and is 0 along the strokes of `hold`: there the camera's strap presses the cloth to
the body. Between two chains side by side the share goes over from one to the other.
A ball in the body just touches each chain's low end at rest, so the cloth swings out and aside and not in.
The joints are added after all others, so the numbers of those stay; the clips name their joints and turn no loose one.
"""
import dataclasses
import io

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import cast
from carry import quantized, seen, unit

UNDER = 0.008                       # metres below the first row from where the blouse is painted over
ROUND = 0.030                       # metres round a piece in which the cloth's colour is looked for
BLUR = 60                           # texels: how far that colour is carried in, softly
SLACK = 0.1                         # how far past a triangle's side, in its own measure, a place may lie where no triangle covers it
MARGIN = 16                         # texels round a piece in its own picture


@dataclasses.dataclass(frozen=True)
class Loose:
    """One table [[loose]]: metres at rest, x to her left negative, y up."""
    name: str                       # of the springs; the joints are name0, name1, ..., the material is Loose + name
    cloth: str                      # a part of the garment's material name
    side: str                       # front or back
    pieces: list                    # sheets of rows (x, y at one side, x, y at the other), from the held row to the free edge
    cells: tuple                    # quads along a row, and from the first row to the last
    lift: tuple                     # metres off the garment: at the first row, at the last
    grow: float                     # metres round a piece that are painted over with it: its outline and painted shadow
    chains: list                    # (x, y of the top, x, y of the low end), by x
    hold: list                      # strokes along which the cloth is held: held wholly up to so many metres from it, free from so
                                    # many, x, y, x, y, ...
    stiffness: float
    drag: float
    gravity: float
    ball: float                     # metres: the radius of the body's ball under a low end
    bearer: str = ""                # the joint the chains hang from; none given: the one that bears most of the cloth at their top
    hit: float = 0.004


def eased(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def grid(rows, across, down):
    """The places (down + 1, across + 1, 2) of a sheet between its two side lines, even steps along them."""
    rows = np.asarray(rows, float)
    far = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=1))))
    at = np.linspace(0, far[-1], down + 1)
    line = np.stack([np.interp(at, far, rows[:, c]) for c in range(4)], 1)
    t = np.linspace(0, 1, across + 1)[None, :, None]
    return line[:, None, :2] * (1 - t) + line[:, None, 2:] * t


def stroke_distance(at, stroke):
    """How far the places `at` (n, 2) are from a stroke (x, y, x, y, ...)."""
    points = np.asarray(stroke, float).reshape(-1, 2)
    best = np.full(len(at), np.inf)
    for a, b in zip(points, points[1:]):
        t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        best = np.minimum(best, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1))
    return best


def shares(cut, at):
    """For the places `at` (n, 2), each chain's share of them (n, chains)."""
    chains = np.asarray(cut.chains, float)
    free = np.ones(len(at))
    for low, high, *stroke in cut.hold:
        free *= eased((stroke_distance(at, stroke) - low) / (high - low))
    out = np.zeros((len(at), len(chains)))
    for k, chain in enumerate(chains):
        way = chain[2:] - chain[:2]
        turn = np.interp(at[:, 0], chains[:, 0], np.eye(len(chains))[k])
        out[:, k] = free * turn * eased((at - chain[:2]) @ way / (way @ way))
    return out


def inside(at, outline):
    """Which places (n, 2) are inside a closed outline (m, 2): the edges crossed on the way to one side are odd."""
    odd = np.zeros(len(at), bool)
    for a, b in zip(outline, np.roll(outline, -1, 0)):
        if a[1] != b[1]:
            cross = (a[1] > at[:, 1]) != (b[1] > at[:, 1])
            odd ^= cross & (at[:, 0] < a[0] + (at[:, 1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
    return odd


def apart(at, rows):
    """Metres from the places (n, 2) to a sheet of these rows, 0 inside it."""
    rows = np.asarray(rows, float)
    outline = np.concatenate((rows[:, :2], rows[::-1, 2:]))
    far = stroke_distance(at, np.concatenate((outline, outline[:1])))
    return np.where(inside(at, outline), 0.0, far)


def lay(cooked, tri, at, ahead):
    """The outermost point of the triangles `tri` seen along z at each place (n, 2), `ahead` 1 from the front and -1 from the
    back: the three vertices there (n, 3) and their shares. A place that just misses the cloth is given to the nearest."""
    corners = cooked["positions"][tri].astype(float)
    a, e, g = corners[:, 0], corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    det = e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]
    of, part = np.zeros((len(at), 3), int), np.zeros((len(at), 3))
    for k, p in enumerate(at):
        d = p - a[:, :2]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = (d[:, 0] * g[:, 1] - d[:, 1] * g[:, 0]) / det
            v = (e[:, 0] * d[:, 1] - e[:, 1] * d[:, 0]) / det
        room = np.where(np.abs(det) > 1e-12, np.minimum(np.minimum(u, v), 1 - u - v), -np.inf)
        z = np.where(room >= -1e-6, ahead * (a[:, 2] + u * e[:, 2] + v * g[:, 2]), -np.inf)
        best = int(np.argmax(z if np.isfinite(z).any() else room))
        if room[best] < -SLACK:
            raise ValueError("[[loose]]: no cloth at x %.4f y %.4f" % tuple(p))
        of[k], part[k] = tri[best], (1 - u[best] - v[best], u[best], v[best])
    return of, part


def patch(cooked, tri, at, ahead):
    """The triangles of `tri` joined to the one at the place `at` (2) by common vertices: up to the seams of the picture, where
    the vertices are doubled."""
    count = len(cooked["positions"])
    edges = np.concatenate((tri[:, :2], tri[:, 1:]))
    _, label = connected_components(coo_matrix((np.ones(len(edges)), edges.T.astype(int)), (count, count)), False)
    return tri[label[tri[:, 0]] == label[lay(cooked, tri, at[None], ahead)[0][0, 0]]]


def dense(cooked, of, part):
    """The weights (n, joints) of points given by three vertices and their shares."""
    out = np.zeros((len(of), len(cooked["joints"])))
    rows = np.arange(len(of))
    for c in range(3):
        for k in range(4):
            np.add.at(out, (rows, cooked["joint_ids"][of[:, c], k]), part[:, c] * cooked["weights"][of[:, c], k] / 255.0)
    return out


def paint_over(cooked, images, cut, ahead):
    """The garment's picture without the pieces: from UNDER below their first row down, and `grow` round them, the colour of the cloth
    beside them. The garment's materials take it; returns the number of the picture as it was."""
    _, materials = cast.triangles(cooked, cut.cloth)
    index = cooked["materials"][materials[0]]["image"]
    old = cast.picture(images, index)
    places = np.concatenate((cooked["positions"], cooked["normals"]), 1).astype(float)
    r, c, v, size = cast.on_surface(cooked, images, cut.cloth, places)
    top = min(y for piece in cut.pieces for y in (piece[0][1], piece[0][3])) - UNDER
    here = np.nonzero((v[:, 5] * ahead > 0) & (v[:, 1] < top))[0]
    far = np.min([apart(v[here, :2], piece) for piece in cut.pieces], 0)
    over, source = np.zeros(size, bool), np.zeros(size, bool)
    source[r[here[far < ROUND]], c[here[far < ROUND]]] = True
    over[r[here[far < cut.grow]], c[here[far < cut.grow]]] = True
    source &= ~over & (old[..., 3] > 127)
    if not over.any() or not source.any():
        raise ValueError("[[loose]] %s: nothing of *%s* to paint over" % (cut.name, cut.cloth))
    share = ndimage.gaussian_filter(source.astype(float), BLUR, truncate=8)
    fill = np.stack([ndimage.gaussian_filter(old[..., k] * source.astype(float), BLUR, truncate=8) for k in range(3)], 2)
    fill /= np.maximum(share, 1e-300)[..., None]
    used = np.zeros(size, bool)
    used[r, c] = True
    near, (nr, nc) = ndimage.distance_transform_edt(~over, return_indices=True)
    past = over | (~used & (near < 8))                              # past the seams, where the filter reaches
    new = old.copy()
    new[past, :3] = np.round(fill[nr[past], nc[past]])
    data = io.BytesIO()
    Image.fromarray(new).save(data, "PNG")
    for k in materials:
        toon = cooked["materials"][k]["toon"]
        if toon["shade_image"] == index:
            toon["shade_image"] = len(images)
        cooked["materials"][k]["image"] = len(images)
    images.append((data.getvalue(), "png"))
    return index


def add(cooked, images, cuts):
    """Adds the sheets, joints, springs and balls of the tables `cuts` to the cooked character. Every sheet is laid on the
    garment as it was before any of them."""
    made = []
    tri = cooked["indices"].reshape(-1, 3)
    whole = seen(cooked, images)
    for cut in cuts:
        ahead = 1.0 if cut.side == "front" else -1.0
        if cut.side not in ("front", "back") or np.any(np.diff([c[0] for c in cut.chains]) <= 0):
            raise ValueError("[[loose]] %s: side is front or back, and the chains go by x" % cut.name)
        taken, materials = cast.triangles(cooked, cut.cloth)
        mine = np.zeros(len(tri), bool)
        for part in cooked["parts"]:
            if part["material"] in materials:
                mine[part["first"] // 3:(part["first"] + part["count"]) // 3] = True
        cloth = tri[mine & whole]
        turned = cooked["normals"][cloth][..., 2].mean(1) * ahead > 0
        made.append((cut, ahead, cloth[turned], materials[0]))
    for cut, ahead, cloth, material in made:
        sheet(cooked, images, cut, ahead, cloth, material)


def sheet(cooked, images, cut, ahead, cloth, material):
    """One table: its pieces as one part of one material, its chains."""
    import cook
    across, down = cut.cells
    at, on, order = [], [], []
    for piece in cut.pieces:
        g = grid(piece, across, down)
        first = sum(map(len, at))
        at.append(g.reshape(-1, 2))
        # a sheet that ends at a seam of the picture takes its uv from its own side of it
        on.append(lay(cooked, patch(cooked, cloth, g.mean((0, 1)), ahead), at[-1], ahead))
        for r in range(down):
            for k in range(across):
                a = first + r * (across + 1) + k
                order += [(a, a + 1, a + across + 2), (a, a + across + 2, a + across + 1)]
    count = len(cut.pieces)
    at, order = np.concatenate(at), np.array(order)
    of, part = (np.concatenate([o[k] for o in on]) for k in (0, 1))
    place = (cooked["positions"][of] * part[..., None]).sum(1).astype(float)
    normal = unit((cooked["normals"][of] * part[..., None]).sum(1).astype(float))
    uv = (cooked["uvs"][of] * part[..., None]).sum(1).astype(float)
    base = dense(cooked, of, part)
    place[:, :2] = at
    # where two pieces meet they share their points: no gap opens at the seam
    twin = np.array([int(np.argmin(((at[:k + 1] - p) ** 2).sum(1) > 1e-12)) for k, p in enumerate(at)])
    place, normal, base = place[twin], normal[twin], base[twin]
    lift = np.tile(np.repeat(np.interp(np.linspace(0, 1, down + 1), (0, 1), cut.lift), across + 1), count)
    place += lift[:, None] * normal
    # the chains
    rest = cook.bind_globals(cooked["joints"])
    own, old = shares(cut, at), len(cooked["joints"])
    for k, chain in enumerate(np.asarray(cut.chains, float)):
        ends = np.array((chain[:2], chain[2:]))
        e_of, e_part = lay(cooked, cloth, ends, ahead)
        out = unit((cooked["normals"][e_of] * e_part[..., None]).sum(1).astype(float))
        p = (cooked["positions"][e_of] * e_part[..., None]).sum(1).astype(float)
        p += np.asarray(cut.lift)[:, None] * out
        bearer, under = dense(cooked, e_of, e_part).argmax(1)
        if cut.bearer:
            names = [j["name"] for j in cooked["joints"]]
            if cut.bearer not in names:
                raise ValueError("[[loose]] %s: no joint is named %s" % (cut.name, cut.bearer))
            bearer = under = names.index(cut.bearer)
        world = np.eye(4)
        world[3, :3] = p[0]
        parent = np.eye(4)
        parent[:, :3] = rest[bearer][:, :3]
        cooked["joints"].append({"parent": int(bearer), "name": "%s%d" % (cut.name, k),
                                 "local": (world @ np.linalg.inv(parent))[:, :3], "inverse": np.linalg.inv(world)[:, :3]})
        middle = p[1] - (cut.ball + cut.hit) * out[1]
        offset = (middle - rest[under][3, :3]) @ np.linalg.inv(rest[under][:3, :3])
        cooked["colliders"].append({"joint": int(under), "shape": cook.SPHERE, "offset": [float(x) for x in offset],
                                    "tail": [0.0, 0.0, 0.0], "radius": float(cut.ball)})
        cooked["springs"].append({"name": cut.name, "centre": 0, "colliders": [len(cooked["colliders"]) - 1], "joints": [
            {"joint": old + k, "tail": [float(x) for x in p[1] - p[0]], "hit_radius": cut.hit, "stiffness": cut.stiffness,
             "gravity_power": cut.gravity, "gravity_dir": [0.0, -1.0, 0.0], "drag": cut.drag}]})
    ids, weights = quantized(np.column_stack((base * (1 - own.sum(1, keepdims=True)), own)))
    # its picture: the garment's, cut out round it
    index = paint_over(cooked, images, cut, ahead)
    picture = cast.picture(images, index)
    size = np.array(picture.shape[1::-1])
    low = np.maximum((np.floor(uv.min(0) * size) - MARGIN).astype(int) // 4 * 4, 0)
    high = np.minimum((np.ceil(uv.max(0) * size) + MARGIN).astype(int) // 4 * 4 + 4, size)
    data = io.BytesIO()
    Image.fromarray(picture[low[1]:high[1], low[0]:high[0], :3].copy()).save(data, "PNG")
    images.append((data.getvalue(), "png"))
    uv = (uv * size - low) / (high - low)
    source = cooked["materials"][material]
    toon = {**source["toon"], "shade_image": len(images) - 1, "normal_image": -1, "emissive_image": -1}
    cooked["materials"].append({**source, "name": "Loose" + cut.name, "image": len(images) - 1, "alpha": cook.OPAQUE,
                                "double": True, "toon": toon})
    p = place[order]
    front = (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * normal[order].mean(1)).sum(1)
    order[front < 0] = order[front < 0][:, [0, 2, 1]]
    side = unit(np.cross(normal, (0.0, 1.0, 0.0)))
    cooked["parts"].append({"material": len(cooked["materials"]) - 1, "first": len(cooked["indices"]), "count": order.size})
    cooked["indices"] = np.concatenate((cooked["indices"], (order.ravel() + len(cooked["positions"])).astype(np.uint32)))
    for key, more in (("positions", place), ("normals", normal), ("uvs", uv), ("joint_ids", ids), ("weights", weights),
                      ("tangents", np.column_stack((side, np.ones(len(side)))))):
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    print("loose: %s: %d vertices, %d triangles, %d joints" % (cut.name, len(place), len(order), len(cut.chains)))
