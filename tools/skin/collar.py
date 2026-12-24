"""collar.py - a round collar and buttons made for a VRoid dress (the look's [collar]; docs/DESIGN.md 6.7).

VRoid paints this collar on the dress, and its cloth goes on up the neck: from the side and from behind it was a bare yoke
with no edge and no shadow. Here the tube on the neck is cut off, the painted collar takes the dress's own colour, and a
collar of cloth is laid on the shoulders: from the neckline outward by the length of the cloth, over the surface that is
there, high at the fold round the neck and down to the dress at its edge, in two halves with round corners.
"""
import dataclasses
import io

import numpy as np
from PIL import Image

import carry
import cast
import parting

AROUND = 48                         # columns of each half, from the front to the back
ACROSS = 9                          # rows from the neckline to the edge
DEEP = 0.075                        # metres under the neckline: the place in the chest the dress is looked for from
WAY = 0.015                         # metres round a place over which the dress's weights are averaged
THREAD = (0.80, 0.86)               # the sewn line, shares of the way to the edge


@dataclasses.dataclass(frozen=True)
class Collar:
    """The table [collar] of a look: metres at rest, y up, sRGB colours."""
    cloth: str                      # a part of the material's name
    neckline: float                 # the height the dress is cut off at
    inner: float                    # half the width of the neck there: what is further aside is no neck
    middle: float                   # the neck's z
    width: tuple                    # of the collar: ahead, over the shoulders, behind
    gap: float                      # degrees each half begins from the middle, in front and behind
    corner: float                   # degrees over which its corner is round
    fold: float                     # how high it stands off the dress at the neck ..
    edge: float                     # .. and at its edge
    colour: tuple
    painted: float                  # the height down to which VRoid's collar is painted on the dress ..
    dress: tuple                    # .. which gets this colour from there up, as far aside as `inner` and `width` go
    buttons: tuple = ()             # heights
    button: float = 0.006           # their radius


def top_of(corners, x, z):
    """The height of the highest of the triangles `corners` (n, 3, 3) over each place (x, z), nan where there is none."""
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2]) - (b[:, 2] - a[:, 2]) * (c[:, 0] - a[:, 0])
    flat = np.abs(area) > 1e-10
    a, b, c, area = a[flat], b[flat], c[flat], area[flat]
    x, z = x[:, None], z[:, None]
    wb = ((x - a[:, 0]) * (c[:, 2] - a[:, 2]) - (z - a[:, 2]) * (c[:, 0] - a[:, 0])) / area
    wc = ((b[:, 0] - a[:, 0]) * (z - a[:, 2]) - (b[:, 2] - a[:, 2]) * (x - a[:, 0])) / area
    inside = (wb >= -1e-6) & (wc >= -1e-6) & (wb + wc <= 1 + 1e-6)
    y = np.where(inside, a[:, 1] + wb * (b[:, 1] - a[:, 1]) + wc * (c[:, 1] - a[:, 1]), -np.inf).max(1)
    return np.where(np.isfinite(y), y, np.nan)


def filled(line):
    """`line` with its nans taken from the known places beside them."""
    known = np.isfinite(line)
    return np.interp(np.arange(len(line)), np.nonzero(known)[0], line[known])


def smooth(grid, passes):
    """Each row evened along the half: the dress is of large triangles, whose corners a cloth does not follow."""
    for _ in range(passes):
        grid[:, 1:-1] = 0.25 * grid[:, :-2] + 0.5 * grid[:, 1:-1] + 0.25 * grid[:, 2:]
    return grid


def half(cut, corners, side):
    """The places (rows, columns, 3) of the half on `side` (-1, 1), from the front to the back, and which way is out there."""
    turn = np.radians(np.linspace(cut.gap, 180 - cut.gap, AROUND))
    way = np.column_stack((side * np.sin(turn), np.cos(turn)))
    # the dress in the upright plane of each column, seen from inside the chest: from over the neck down to the waist. Asked from
    # above, the back, which stands upright, was not found
    tilt = np.radians(np.arange(88.0, -30.0, -1.0))
    origin = np.array([0.0, cut.neckline - DEEP, cut.middle])
    ways = np.stack((way[:, :1] * np.cos(tilt), np.broadcast_to(np.sin(tilt), (AROUND, len(tilt))), way[:, 1:] * np.cos(tilt)), 2)
    far = carry.outermost(corners, origin, ways.reshape(-1, 3)).reshape(AROUND, len(tilt))
    ahead, aside, behind = cut.width
    c = np.cos(turn)
    wide = aside + np.where(c > 0, ahead - aside, behind - aside) * c ** 2
    near = np.minimum(np.degrees(turn) - cut.gap, 180 - cut.gap - np.degrees(turn)) / cut.corner
    wide = wide * np.sqrt(np.clip(1 - np.clip(1 - near, 0, 1) ** 2, 0.02, 1))
    rows = np.linspace(0, 1, ACROSS)
    grid = np.zeros((ACROSS, AROUND, 3))
    for k in range(AROUND):
        line = np.where(far[k] > 0, far[k], np.nan)
        first = np.nonzero(np.isfinite(line))[0][0]                 # the neckline: the first of the dress on the way down
        there = origin + ways[k, first:] * filled(line)[first:, None]
        gone = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(there, axis=0), axis=1))))
        grid[:, k] = np.column_stack([np.interp(rows * wide[k], gone, there[:, i]) for i in range(3)])
    grid = smooth(grid, 6)
    out = np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0)) * -side
    out /= np.linalg.norm(out, axis=2)[..., None]
    lift = cut.edge + (cut.fold - cut.edge) * (1 - rows) ** 1.6
    return grid + out * lift[:, None, None], out


def shell(grid, out, side):
    """The drawn sheet of a half: the cloth, its edge turned down to the dress all round, and a row down inside the neck.
    Places, uvs (round, across) and triangles."""
    rows, columns = grid.shape[:2]
    inner = grid[0] * (0.86, 1, 1) - (0, 0.012, 0)
    under = grid - 0.006 * out
    sheet = np.concatenate((inner[None], grid, under[-1:]))         # from inside the neck, over the fold, down at the edge
    ends = [np.concatenate((inner[None, c], under[:, c], under[-1:, c]))[:, None] for c in (0, -1)]     # and down at the two ends
    sheet = np.concatenate((ends[0], sheet, ends[1]), 1)
    v = np.concatenate(([0.0], np.linspace(0, 1, rows), [1.0]))
    u = np.concatenate(([0.0], np.linspace(0, 1, columns), [1.0]))
    uv = np.stack(np.broadcast_arrays(u[None], v[:, None]), 2)
    r, c = np.mgrid[0:sheet.shape[0] - 1, 0:sheet.shape[1] - 1]
    a = (r * sheet.shape[1] + c).ravel()
    b, d, e = a + 1, a + sheet.shape[1], a + sheet.shape[1] + 1
    tri = np.concatenate((np.column_stack((a, d, b)), np.column_stack((b, d, e))))
    return sheet.reshape(-1, 3), uv.reshape(-1, 2), tri if side < 0 else tri[:, [0, 2, 1]]


def button(cut, corners, y):
    """A button on the front at the height `y`: a low dome."""
    front = corners[(corners[..., 2].mean(1) > 0)]
    # the front stands upright: ask for it lying down, z for y
    z = top_of(front[..., [0, 2, 1]], np.zeros(1), np.array([y]))[0]
    turn = np.radians(np.arange(0, 360, 30.0))
    rings = [(1.0, -0.002), (1.0, 0.0012), (0.72, 0.0024)]
    p = [np.column_stack((cut.button * r * np.sin(turn), y + cut.button * r * np.cos(turn), np.full(12, z + up)))
         for r, up in rings] + [np.array([[0.0, y, z + 0.0020]])]
    p, tri = np.concatenate(p), []
    for k in range(2):
        for i in range(12):
            a, b = 12 * k + i, 12 * k + (i + 1) % 12
            tri += [[a, b, a + 12], [b, b + 12, a + 12]]
    tri += [[24 + i, 24 + (i + 1) % 12, 36] for i in range(12)]
    return p, np.full((len(p), 2), (0.5, 0.4)), np.array(tri)


def facing(p, tri, outward):
    """The triangles turned so that their fronts look along `outward`, and the normals."""
    f = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    if (f * outward).sum() < 0:
        tri, f = tri[:, [0, 2, 1]], -f
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, tri[:, k], f)
    return tri, n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def cloth(cut):
    """The collar's picture: its colour, a sewn line, a little darker at the neck and at the very edge."""
    v = (np.arange(256) + 0.5) / 256
    shade = 1 - 0.16 * np.clip(1 - v / 0.25, 0, 1) - 0.10 * np.clip((v - 0.95) / 0.05, 0, 1)
    shade = np.where((v > THREAD[0]) & (v < THREAD[1]), 0.88, shade)
    linear = (np.array(cut.colour) / 255) ** 2.2 * shade[:, None]
    row = np.round(255 * linear ** (1 / 2.2)).astype(np.uint8)
    data = io.BytesIO()
    Image.fromarray(np.broadcast_to(row[:, None], (256, 16, 3)).copy()).save(data, "PNG")
    return data.getvalue()


def dye(cooked, images, cut):
    """Gives VRoid's painted collar, with the line round it, the colour of the dress."""
    _, materials = cast.triangles(cooked, cut.cloth)
    index = cooked["materials"][materials[0]]["image"]
    old = cast.picture(images, index).copy()
    r, c, place, size = cast.on_surface(cooked, images, cut.cloth, cooked["positions"])
    of = np.zeros(size, bool)
    there = (place[:, 1] > cut.painted) & (np.abs(place[:, 0]) < cut.inner + cut.width[1])
    of[r[there], c[there]] = True
    for axis in (0, 1):                                             # past the seams, where the filter reaches
        for step in (3, -3):
            of |= np.roll(of, step, axis)
    old[of, :3] = cut.dress
    data = io.BytesIO()
    Image.fromarray(old).save(data, "PNG")
    for k in range(len(cooked["materials"])):                       # the light and the shade read one picture
        toon = cooked["materials"][k]["toon"]
        if k in materials and toon["shade_image"] == index:
            toon["shade_image"] = len(images)
        if k in materials:
            cooked["materials"][k]["image"] = len(images)
    images.append((data.getvalue(), "png"))


def trim(cooked, cut):
    """Takes the tube on the neck off the dress."""
    part = parting.part_of(cooked, cut.cloth)
    p = cooked["positions"]
    height = np.where(np.abs(p[:, 0]) < cut.inner, cut.neckline - p[:, 1], 1.0)
    tube = parting.part_at(cooked, part, 0.0, "Tube", height)
    parting.leave_out(cooked, tube)


def add(cooked, images, cut):
    dye(cooked, images, cut)
    trim(cooked, cut)
    taken, _ = cast.triangles(cooked, cut.cloth)
    corners = cooked["positions"][taken].astype(float)
    pieces = []
    for side in (-1, 1):
        p, uv, tri = shell(*half(cut, corners, side), side)
        pieces.append((p, uv, *facing(p, tri, (0, 1, 0))))
    for y in cut.buttons:
        p, uv, tri = button(cut, corners, y)
        pieces.append((p, uv, *facing(p, tri, (0, 0, 1))))
    first = np.cumsum([0] + [len(q[0]) for q in pieces])
    p, uv, n = (np.concatenate([q[k] for q in pieces]) for k in (0, 1, 3))
    tri = np.concatenate([q[2] + k for q, k in zip(pieces, first)])
    # it goes with the trunk: an arm let down would take its side along
    old = np.unique(taken)
    dense = np.zeros((len(old), len(cooked["joints"])))
    for k in range(4):
        np.add.at(dense, (np.arange(len(old)), cooked["joint_ids"][old, k]), cooked["weights"][old, k] / 255.0)
    dense[:, [k for k, j in enumerate(cooked["joints"]) if "Arm" in j["name"] or "Bust" in j["name"]]] = 0.0
    trunk = dense.sum(1) > 0.3
    off = ((p[:, None] - cooked["positions"][old[trunk]][None]) ** 2).sum(2)
    near = np.exp(-(off - off.min(1, keepdims=True)) / (2 * WAY ** 2))
    ids, weights = carry.quantized(near / near.sum(1, keepdims=True) @ dense[trunk])
    across = np.cross(n, (0.0, 0.0, 1.0)) + (1e-6, 0, 0)
    across /= np.linalg.norm(across, axis=1)[:, None]
    images.append((cloth(cut), "png"))
    source = cooked["materials"][parting.part_of(cooked, cut.cloth)["material"]]
    toon = {**source["toon"], "shade_image": len(images) - 1, "normal_image": -1, "emissive_image": -1, "outline_image": -1}
    cooked["materials"].append({**source, "name": "Collar", "image": len(images) - 1, "toon": toon, "double": True})
    cooked["parts"].append({"material": len(cooked["materials"]) - 1, "first": len(cooked["indices"]), "count": tri.size})
    cooked["indices"] = np.concatenate((cooked["indices"], (tri.ravel() + len(cooked["positions"])).astype(np.uint32)))
    for key, more in (("positions", p), ("normals", n), ("uvs", uv), ("joint_ids", ids), ("weights", weights),
                      ("tangents", np.column_stack((across, np.ones(len(p)))))):
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    print("collar: %d vertices, %d triangles, %d buttons" % (len(p), len(tri), len(cut.buttons)))
