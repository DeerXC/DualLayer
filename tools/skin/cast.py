"""cast.py - the shade that is there in every light, painted into the figure's textures as it is cooked (cook.py --look;
docs/DESIGN.md 6.7): shadows one part throws on another (the fringe on the brow, the chin on the neck, the hem on the
thighs), the folds of the blouse, and the tints of the face.

The game's shadow map is made for the town: a texel of it is wider than a lock of hair, and with the sun behind her it
says nothing about her brow. In drawn pictures these shadows are there in every light, because they say what lies over
what. So they are found once, at rest, by a small shadow map of their own: the throwing part is drawn from the light's
side into a grid of depths, each texel of the receiving part's texture is taken to its place on the surface, and it is
in the shadow when the grid holds something nearer to the light, less than `far` away.
The shadow is soft over a pixel or two of the grid, as each texel is asked for at the points of a small disc.

VRoid's blouse is white and smooth, so its folds are drawn as a painter would: strokes given on the figure seen from the
front or from behind, wide where the cloth is held and pointed at the end, one edge hard and one soft (`fold`).
VRoid's face is one flat colour, so its tints are painted too: soft spots of it (`tint`), as the blush and the lips.
"""
import io

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator

GRID = 0.0008       # metres: a cell of the depth grid
BIAS = 0.002        # metres a thrower has to stand off, so a surface throws nothing on itself
DISC = 24           # points a texel asks the grid at
SEAM = 3            # texels painted past a triangle's edge, for the texture's filter


def raster(corners, values, shape):
    """Draws 2D triangles (n, 3, 2) in pixels: yields for each its rows, columns and `values` (n, 3, k) blended there."""
    for tri, value in zip(corners, values):
        low = np.maximum(np.floor(tri.min(0)).astype(int), 0)
        high = np.minimum(np.ceil(tri.max(0)).astype(int) + 1, (shape[1], shape[0]))
        if (high <= low).any():
            continue
        x, y = np.meshgrid(np.arange(low[0], high[0]) + 0.5, np.arange(low[1], high[1]) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = tri
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-12:
            continue
        wb = ((x - ax) * (cy - ay) - (y - ay) * (cx - ax)) / area
        wc = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / area
        wa = 1 - wb - wc
        inside = (wa >= -1e-6) & (wb >= -1e-6) & (wc >= -1e-6)
        r, c = np.nonzero(inside)
        if len(r):
            w = np.stack((wa[inside], wb[inside], wc[inside]), 1)
            yield r + low[1], c + low[0], w @ value


def triangles(cooked, name):
    """The corners' indices (n, 3) of the parts whose material's name holds `name`, and those materials."""
    parts = [p for p in cooked["parts"] if name in cooked["materials"][p["material"]]["name"]]
    if not parts:
        raise ValueError("no material is named *%s*" % name)
    runs = [cooked["indices"][p["first"]:p["first"] + p["count"]].reshape(-1, 3) for p in parts]
    return np.concatenate(runs), sorted({p["material"] for p in parts})


def picture(images, index):
    return np.asarray(Image.open(io.BytesIO(images[index][0])).convert("RGBA"))


def on_surface(cooked, images, on, values):
    """`values` (a row a vertex) at every texel of the texture of `on`: rows, columns, values, the texture's size."""
    taken, materials = triangles(cooked, on)
    height, width = picture(images, cooked["materials"][materials[0]]["image"]).shape[:2]
    pieces = list(raster(cooked["uvs"][taken] * (width, height), values[taken], (height, width)))
    return tuple(np.concatenate([piece[k] for piece in pieces]) for k in range(3)) + ((height, width),)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def shadow(cooked, images, on, thrower, way, far, soft):
    """The share of shadow (H, W; 0 .. 1) on the texture of `on`, and where the texture is used at all."""
    way = np.asarray(way, float) / np.linalg.norm(way)              # toward the light
    u = np.cross(way, (0.0, 0.0, 1.0) if abs(way[2]) < 0.9 else (1.0, 0.0, 0.0))
    u /= np.linalg.norm(u)
    axes = np.stack((u, np.cross(way, u), way), 1)                  # a place times this: across, across, toward the light
    seen = cooked["positions"].astype(float) @ axes
    thrown, materials = triangles(cooked, thrower)
    low = seen[thrown].reshape(-1, 3).min(0)[:2] - 2 * GRID
    size = np.ceil((seen[thrown].reshape(-1, 3).max(0)[:2] - low) / GRID).astype(int) + 3
    grid = np.full((size[1], size[0]), -np.inf)
    alpha = picture(images, cooked["materials"][materials[0]]["image"])[..., 3]
    uv = np.concatenate((seen[:, 2:], cooked["uvs"]), 1)
    for r, c, v in raster((seen[thrown][..., :2] - low) / GRID, uv[thrown], grid.shape):
        solid = alpha[(v[:, 2] % 1 * alpha.shape[0]).astype(int) % alpha.shape[0],
                      (v[:, 1] % 1 * alpha.shape[1]).astype(int) % alpha.shape[1]] > 127
        np.maximum.at(grid, (r[solid], c[solid]), v[solid, 0])
    turned = cooked["normals"].astype(float) @ way
    r, c, v, size_on = on_surface(cooked, images, on, np.concatenate((seen, turned[:, None]), 1))
    turn = np.arange(DISC) * 2.39996                                # a disc filled by the golden angle
    disc = np.sqrt((np.arange(DISC) + 0.5) / DISC)[:, None] * np.stack((np.cos(turn), np.sin(turn)), 1) * soft
    dark = np.zeros(len(r))
    for step in disc:
        k = np.floor((v[:, :2] + step - low) / GRID).astype(int)
        on_grid = (k >= 0).all(1) & (k < size).all(1)
        over = np.full(len(r), -np.inf)
        over[on_grid] = grid[k[on_grid, 1], k[on_grid, 0]]
        dark += (over - v[:, 2] > BIAS) & (over - v[:, 2] < far)
    # a surface turned from the light is in its own shade already
    return gather(r, c, dark / len(disc) * smooth(0.0, 0.25, v[:, 3]), size_on)


def gather(r, c, dark, size):
    """The share of shade as a picture, and where the picture is used."""
    share, used = np.zeros(size), np.zeros(size, bool)
    np.maximum.at(share, (r, c), dark)
    used[r, c] = True
    return share, used


def fold(cooked, images, on, side, lines):
    """The shade of drawn folds: `lines` are strokes (width, x0, y0, x1, y1, ...) in metres on the figure at rest, seen
    from `side` ("front" or "back"). A fold starts where the cloth is held (a seam, the belt), as wide as `width`, and runs
    out to a point. The edge on the left of the stroke's way is hard, the other soft."""
    to_eye = 1.0 if side == "front" else -1.0
    values = np.concatenate((cooked["positions"], cooked["normals"]), 1).astype(float)
    r, c, v, size = on_surface(cooked, images, on, values)
    dark = np.zeros(len(r))
    for width, *line in lines:
        points = np.asarray(line, float).reshape(-1, 2)
        lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
        gone = np.concatenate(([0], np.cumsum(lengths))) / lengths.sum()
        for a, b, length, t0, t1 in zip(points, points[1:], lengths, gone, gone[1:]):
            along = (b - a) / length
            t = np.clip((v[:, :2] - a) @ along, 0, length)
            off = v[:, :2] - a - t[:, None] * along
            across = along[0] * off[:, 1] - along[1] * off[:, 0]     # + on the left of the way
            half = 0.5 * width * (1.02 - (t0 + (t1 - t0) * t / length)) ** 0.8
            far = np.linalg.norm(off, axis=1)
            edge = np.where(across > 0, 0.0008, 0.5 * half)          # metres over which the shade ends
            dark = np.maximum(dark, np.clip((half - far) / edge + 0.5 * (across > 0), 0, 1))
    return gather(r, c, dark * smooth(0.05, 0.35, to_eye * v[:, 5]), size)


def under(cooked, images, on, line, axis, soft):
    """All of the skin over a line drawn round the body: (degrees from straight ahead, metres up), the same on both sides,
    round the upright axis at z = `axis`. The shadow of the head on the neck: thrown by the real chin and the real locks
    it was a row of scallops with a lit hole under the jaw."""
    turns, heights = np.array(line, float).T
    place = cooked["positions"].astype(float)
    # degrees and metres change quickly where the axis is near, so the texel's own place is asked, not the corners' turns
    r, c, v, size = on_surface(cooked, images, on, place)
    turn = np.degrees(np.arctan2(np.abs(v[:, 0]), v[:, 2] - axis))
    edge = PchipInterpolator(turns, heights)(np.clip(turn, turns[0], turns[-1]))
    aside = smooth(0.0, 0.01, 0.12 - np.abs(v[:, 0]))               # no hand and no arm that hangs beside
    return gather(r, c, smooth(-soft, soft, v[:, 1] - edge) * aside, size)


def tint(cooked, images, on, spots):
    """Soft spots of colour on the front of the figure: [x, y, half its width, half its height, soft], metres at rest; one off
    the middle is on both sides. `soft` 1 fades from its middle, 0 is flat to a drawn edge."""
    values = np.concatenate((cooked["positions"], cooked["normals"]), 1).astype(float)
    r, c, v, size = on_surface(cooked, images, on, values)
    dark = np.zeros(len(r))
    for x, y, wide, high, soft in spots:
        far = np.hypot((np.abs(v[:, 0]) - abs(x)) / wide, (v[:, 1] - y) / high)
        dark = np.maximum(dark, 1 - smooth(1 - max(soft, 0.12), 1.0, far))
    return gather(r, c, dark * smooth(-0.1, 0.2, v[:, 5]), size)


def spread(share, used):
    """Carries the shadow SEAM texels past the triangles' edges."""
    for _ in range(SEAM):
        best, now = share.copy(), used.copy()
        for axis in (0, 1):
            for step in (-1, 1):
                near, there = np.roll(share, step, axis), np.roll(used, step, axis)
                best = np.where(~used & there, np.maximum(best, near), best)
                now |= there
        share, used = best, now
    return share


def past_seams(cooked, on, data, steps):
    """A picture (H, W, ...) with what lies along the edges of the used parts carried `steps` texels past them, so that the
    texture's filter and its smaller copies take nothing foreign in at a seam."""
    taken, _ = triangles(cooked, on)
    height, width = data.shape[:2]
    data, used = data.astype(float), np.zeros((height, width), bool)
    for r, c, _ in raster(cooked["uvs"][taken] * (width, height), cooked["uvs"][taken], (height, width)):
        used[r, c] = True
    for _ in range(2):                                              # the last texels inside are half the other side's
        used &= np.roll(used, 1, 0) & np.roll(used, -1, 0) & np.roll(used, 1, 1) & np.roll(used, -1, 1)
    for _ in range(steps + 2):
        total, count = np.zeros(data.shape), np.zeros(used.shape)
        for axis in (0, 1):
            for step in (-1, 1):
                there = np.roll(used, step, axis)
                total += np.roll(data, step, axis) * there[..., None]
                count += there
        new = ~used & (count > 0)
        data[new] = total[new] / count[new][:, None]
        used |= new
    return np.round(data).astype(np.uint8)


def paint(cooked, images, casts):
    """Paints the shades `casts`, tables of: on (a part of the material's name), colour (linear: what is left of the
    light in the shade), and one of: by (the part that throws), ways (toward the light, one or more), far (metres the
    shadow reaches), soft (metres), above (if given: the height it ends at, soft over 6 mm), within
    (metres to each side of the body's middle); folds (strokes) and side; under (a line), axis and soft;
    spots (tint)."""
    for cast in casts:
        on = cast["on"]
        if "by" in cast:
            shares = [shadow(cooked, images, on, cast["by"], way, cast["far"], cast["soft"]) for way in cast["ways"]]
            share, used = np.max([s for s, _ in shares], 0), shares[0][1]
            place = np.abs(cooked["positions"][:, :2].astype(float))
            r, c, v, size = on_surface(cooked, images, on, place)
            ends = smooth(-0.003, 0.003, v[:, 1] - cast.get("above", -1.0)) * smooth(-0.01, 0.01, cast.get("within", 9.0) - v[:, 0])
            share = share * gather(r, c, ends, size)[0]
        elif "under" in cast:
            share, used = under(cooked, images, on, cast["under"], cast["axis"], cast["soft"])
        elif "folds" in cast:
            share, used = fold(cooked, images, on, cast["side"], cast["folds"])
        else:
            share, used = tint(cooked, images, on, cast["spots"])
        print("cast: %s on *%s*: %.1f %% of its texture" % (
            cast.get("by") or next(k for k in ("under", "folds", "spots") if k in cast), on, 100 * (share > 0.5).sum() / max(used.sum(), 1)))
        share = spread(share, used)[..., None]
        _, materials = triangles(cooked, on)
        for index in {cooked["materials"][m]["image"] for m in materials}:
            old = picture(images, index)
            linear = (old[..., :3] / 255.0) ** 2.2 * (1 - share * (1 - np.asarray(cast["colour"], float)))
            out = np.dstack((np.round(255 * np.clip(linear, 0, 1) ** (1 / 2.2)).astype(np.uint8), old[..., 3]))
            data = io.BytesIO()
            Image.fromarray(out).save(data, "PNG")
            images[index] = (data.getvalue(), "png")
