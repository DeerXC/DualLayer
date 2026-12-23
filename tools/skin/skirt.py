"""skirt.py - the pleated skirt, made anew in place of VRoid's (cook.py --skirt; docs/DESIGN.md 6.7).

VRoid's skirt is a cone of 60 columns with shallow waves: 6 rows of particles, too few to fold over a raised thigh, and
no cloth in the waves to give when the thigh comes up, so it bunched at the hip. This one is cut as the real garment is:
PLEATS knife pleats, all turned the same way, each a face as wide as its share of the round, a fold under the next pleat
and the way back up to the next crease. The round of cloth is then half as long again as the round of the hem, and a
raised thigh opens the pleats instead of pulling the skirt along.

The outline is fitted to the figure: at the waist it is VRoid's own band, at the hem an ellipse (HEM), between them the
larger of a straight fall and the body with room for the pleats. The weights of VRoid's skirt are taken over by place,
smoothed; the game tells the waistband from the rest by them (render/Skirt.h). The picture is painted here too: the cloth's
colour, the stripe, and the shade that is always there, under each crease and on the way back.
"""
import io

import numpy as np
from PIL import Image

from carry import quantized

PLEATS = 24
FACE = (0.0, 0.5)                   # columns of a face from its crease, shares of a pleat's part of the round; the last
LAP = (0.42, 0.34)                  # column is the fold, this share of a pleat under the next one: at the band, at the hem
DEPTH = (0.004, 0.007)              # metres from the crease in to the fold: seen along the hem each fold is a tooth so deep
ROWS = (1.114, 1.095, 1.076, 1.045, 1.010, 0.970, 0.928, 0.886, 0.844, 0.802, 0.762, 0.728, 0.698)   # metres up
CAGE = 2 * PLEATS                   # columns of the cage
BAND = 2                            # rows of quads that are the waistband: flat, and carried by the hips (render/Skirt.cpp)
HEM = (0.212, 0.158, 0.184, -0.006) # metres: half the hem's width, its depth ahead and behind, and its middle's z
HIDDEN = (0.875, 1.085, 0.22)       # metres: the body from the top of the thighs to the waistband, and how far aside
CLEAR = 0.007                       # metres between the body and the fold
WAY = 0.020                         # metres round a place over which VRoid's weights are averaged

CELL = 96                           # texels across a pleat, from crease to crease, the way back included
BACK = 24                           # of them the way back
TALL = 1024
CLOTH = (44, 57, 100)               # sRGB
STRIPE = (226, 228, 234)
STRIPES = ((0.717, 0.725), (0.733, 0.741))      # metres up
UNDER = 0.50                        # what is left of the light under the next crease
CREASE = 1.9                       # and on the pressed edge


def ellipse(turn, half, ahead, behind):
    """The radius of an oval of `half` its width and two depths, at `turn` from straight ahead."""
    s, c = np.sin(turn), np.cos(turn)
    return 1.0 / np.sqrt((s / half) ** 2 + (c / np.where(c > 0, ahead, behind)) ** 2)


def widest(p, y, z, turns, near=0.022):
    """The largest radius round (0, z) of the points `p` within `near` of height `y`, for each of `turns` (a window of 9
    degrees)."""
    p = p[np.abs(p[:, 1] - y) < near]
    a, r = np.arctan2(p[:, 0], p[:, 2] - z), np.hypot(p[:, 0], p[:, 2] - z)
    off = np.abs((a[None] - turns[:, None] + np.pi) % (2 * np.pi) - np.pi)
    return np.where(off < np.radians(9), r[None], 0.0).max(1) if len(p) else np.zeros(len(turns))


def round_smooth(r, passes):
    for _ in range(passes):
        r = 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)
    return r


def outline(skirt, body):
    """Radii (rows, 360) of the creases, a degree apart, and the z of the axis they stand round at each row: the waist lies ahead
    of the middle of the hem, and turns taken round one axis crowded the pleats at the small of the back."""
    turns = np.radians(np.arange(360.0))
    held = np.concatenate([q[np.abs(q[:, 1] - ROWS[BAND]) < 0.02] for q in (skirt, body)])
    middle = 0.5 * (held[:, 2].min() + held[:, 2].max())
    band = ellipse(turns, np.abs(held[:, 0]).max(), held[:, 2].max() - middle, held[:, 2].max() - middle)
    band = round_smooth(np.maximum(band, widest(held, ROWS[BAND], middle, turns) + 0.003), 40)
    radii, axis = [], []
    for y in ROWS:
        t = np.clip((ROWS[BAND] - y) / (ROWS[BAND] - ROWS[-1]), 0, 1)
        z = middle + (HEM[3] - middle) * t
        fall = band + (ellipse(turns, *HEM[:3]) - band) * t ** 0.85
        depth = DEPTH[0] + (DEPTH[1] - DEPTH[0]) * t
        need = widest(body, y, z, turns) + CLEAR + depth if t > 0 else 0.0
        radii.append(round_smooth(np.maximum(fall, need), 40) if t > 0 else band)
        axis.append(z)
    return np.array(radii), np.array(axis)


def columns():
    """Per column of a pleat: its share of the way to the next crease, of the lap, of the depth."""
    return [(f, 0.0, f * 0.45) for f in FACE] + [(1.0, 1.0, 1.0)]


def sheet(skirt, body):
    """The places (rows, columns, 3) of the cage."""
    radii, axis = outline(skirt, body)
    turns = np.radians(np.arange(361.0))
    grid = []
    for k, y in enumerate(ROWS):
        r = np.append(radii[k], radii[k][0])
        ring = np.column_stack((r * np.sin(turns), r * np.cos(turns)))
        gone = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))))
        t = np.clip((ROWS[BAND] - y) / (ROWS[BAND] - ROWS[-1]), 0, 1)
        lap, depth = LAP[0] + (LAP[1] - LAP[0]) * t, DEPTH[0] + (DEPTH[1] - DEPTH[0]) * t
        if k <= BAND:
            lap, depth = 0.0, 0.0
        row = []
        for pleat in range(PLEATS):
            for c, (share, under, deep) in enumerate(columns()):
                at = (share if k > BAND else c / 3) + under * lap
                turn = np.interp((pleat + at) / PLEATS % 1.0 * gone[-1], gone, turns)
                radius = np.interp(turn, turns, r) - deep * depth
                row.append((radius * np.sin(turn), y, radius * np.cos(turn) + axis[k]))
        grid.append(row)
    return np.array(grid)


def cage(skirt, body):
    """The cage the pleats hang on (render/Skirt.h): the outline without its folds, a crease and the middle of a face a pleat, row
    by row; and the triangles that say which way is out."""
    radii, axis = outline(skirt, body)
    turns = np.radians(np.arange(361.0))
    out = []
    for k, y in enumerate(ROWS):
        r = np.append(radii[k], radii[k][0])
        ring = np.column_stack((r * np.sin(turns), r * np.cos(turns)))
        gone = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))))
        turn = np.interp(np.arange(CAGE) / CAGE * gone[-1], gone, turns)
        radius = np.interp(turn, turns, r)
        out.append(np.column_stack((radius * np.sin(turn), np.full(CAGE, y), radius * np.cos(turn) + axis[k])))
    return np.array(out)


def faces(grid):
    """The drawn mesh: each face and each way back a strip of its own, so a crease is sharp. Places, uvs, triangles, and
    per vertex its row and column in the grid."""
    rows, across = grid.shape[:2]
    per = len(FACE) + 1
    p, n, uv, tri = [], [], [], []
    for pleat in range(PLEATS):
        first = pleat * per
        face = [(first + c, (columns()[c][0]) * (CELL - BACK)) for c in range(per)]
        back = [(first + per - 1, CELL - BACK), ((first + per) % across, CELL)]
        for strip in (face, back):
            for top, low in ((0, BAND), (BAND, rows - 1)):          # and the band is a strip apart
                at = grid[top:low + 1][:, [c for c, _ in strip]]
                normal = np.zeros_like(at)
                start = len(p)
                wide = len(strip)
                for r in range(low - top):
                    for c in range(wide - 1):
                        a, b, d, e = at[r, c], at[r, c + 1], at[r + 1, c], at[r + 1, c + 1]
                        # the way back runs against the face it lies under: cut along the other diagonal, both bend alike. Cut
                        # the same way they crossed when the cloth twisted, a dark tooth on the face at every row
                        cut = ((a, d, b), ((r, c), (r + 1, c), (r, c + 1))), ((b, d, e), ((r, c + 1), (r + 1, c), (r + 1, c + 1)))
                        if strip is back:
                            cut = ((a, d, e), ((r, c), (r + 1, c), (r + 1, c + 1))), ((a, e, b), ((r, c), (r + 1, c + 1), (r, c + 1)))
                        for corners, keys in cut:
                            f = np.cross(corners[1] - corners[0], corners[2] - corners[0])
                            for key in keys:
                                normal[key] += f
                            tri.append([start + q[0] * wide + q[1] for q in keys])
                normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
                p += list(at.reshape(-1, 3))
                n += list(normal.reshape(-1, 3))
                uv += [((pleat * CELL + u) / (PLEATS * CELL), (ROWS[0] - ROWS[r]) / (ROWS[0] - ROWS[-1]))
                       for r in range(top, low + 1) for _, u in strip]
    p, n, tri = np.array(p), np.array(n), np.array(tri)
    out = p * (1, 0, 1) - (0, 0, HEM[3])
    if (np.sum(n * out, 1)).mean() < 0:                             # the game's front: the cross product along the normal
        n, tri = -n, tri[:, [0, 2, 1]]
    return p, n, np.array(uv), tri


def weights_from(cooked, old, p):
    """The weights of the vertices `old`, averaged round each place of `p` over WAY."""
    dense = np.zeros((len(old), len(cooked["joints"])))
    for k in range(4):
        np.add.at(dense, (np.arange(len(old)), cooked["joint_ids"][old, k]), cooked["weights"][old, k] / 255.0)
    off = ((p[:, None] - cooked["positions"][old][None]) ** 2).sum(2)
    near = np.exp(-(off - off.min(1, keepdims=True)) / (2 * WAY ** 2))
    return near / near.sum(1, keepdims=True) @ dense


def picture():
    """The skirt's picture: a column of CELL texels a pleat, the band and the hem as ROWS lie."""
    linear = lambda c: (np.array(c, float) / 255) ** 2.2
    y = ROWS[0] - (np.arange(TALL) + 0.5) / TALL * (ROWS[0] - ROWS[-1])
    t = np.clip((ROWS[BAND] - y) / (ROWS[BAND] - ROWS[-1]), 0, 1)[:, None]
    x = np.arange(CELL) + 0.5
    face = CELL - BACK
    lap = (LAP[0] + (LAP[1] - LAP[0]) * t) / (1 + LAP[0] + (LAP[1] - LAP[0]) * t)
    hidden = face * (1 - lap)                                       # texels from the crease to where the next one covers
    u = np.broadcast_to(x[None], (TALL, CELL))
    shade = 1 - (1 - UNDER) * np.clip((u - hidden + 4 + 10 * t) / (4 + 10 * t), 0, 1) ** 1.5
    shade = np.where(u < face, shade, UNDER * 0.9)
    shade = shade * (1.05 - 0.10 * np.clip(u / face, 0, 1))         # the face turns from the light toward its fold
    shade = np.where(u < 7, 1 + (CREASE - 1) * np.clip((7 - u) / 4, 0, 1), shade)
    band = y[:, None] > ROWS[BAND]
    seam = np.abs(y[:, None] - ROWS[BAND]) < 0.0012
    shade = np.where(band, 1.06, shade)
    shade = np.where(seam, 0.55, shade)
    colour = np.broadcast_to(linear(CLOTH), (TALL, CELL, 3)).copy()
    for low, high in STRIPES:
        edge = np.clip(np.minimum(y - low, high - y) / 0.0004 + 0.5, 0, 1)[:, None, None]
        colour = colour * (1 - edge) + linear(STRIPE) * edge
    colour = np.clip(colour * shade[..., None], 0, 1)
    cell = np.round(255 * colour ** (1 / 2.2)).astype(np.uint8)
    data = io.BytesIO()
    Image.fromarray(np.tile(cell, (1, PLEATS, 1))).save(data, "PNG")
    return data.getvalue()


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


def hide(cooked):
    """Takes out the triangles of the body that the skirt covers in every pose (HIDDEN): in the fold of a raised hip the skin
    comes up as high as the waistband, and no shape of the skirt is outside it there."""
    low, high, wide = HIDDEN
    place = cooked["positions"]
    under = (place[:, 1] > low) & (place[:, 1] < high) & (np.abs(place[:, 0]) < wide)
    runs, first, gone = [], 0, 0
    for part in cooked["parts"]:
        run = cooked["indices"][part["first"]:part["first"] + part["count"]].reshape(-1, 3)
        if cooked["materials"][part["material"]]["body"]:
            keep = ~under[run].all(1)
            gone += int((~keep).sum())
            run = run[keep]
        runs.append(run)
        part["first"], part["count"] = first, run.size
        first += run.size
    cooked["indices"] = np.concatenate(runs).ravel()
    print("skirt: %d triangles of the body under it taken out" % gone)


def replace(cooked, images, name="Bottoms"):
    """Puts the pleated skirt in the place of the part whose material's name holds `name`."""
    [index] = [k for k, p in enumerate(cooked["parts"]) if name in cooked["materials"][p["material"]]["name"]]
    part = cooked["parts"][index]
    span = slice(part["first"], part["first"] + part["count"])
    old = np.unique(cooked["indices"][span])
    body = np.unique(np.concatenate([cooked["indices"][q["first"]:q["first"] + q["count"]] for q in cooked["parts"]
                                     if cooked["materials"][q["material"]]["body"]]))
    grid = sheet(cooked["positions"][old].astype(float), cooked["positions"][body].astype(float))
    p, n, uv, tri = faces(grid)
    particles = cage(cooked["positions"][old].astype(float), cooked["positions"][body].astype(float))
    p = np.concatenate((p, particles.reshape(-1, 3)))                # the cage's vertices follow the drawn ones
    way = particles.reshape(-1, 3) * (1, 0, 1) - (0, 0, HEM[3])
    n = np.concatenate((n, way / np.linalg.norm(way, axis=1)[:, None]))
    uv = np.concatenate((uv, np.zeros((particles.size // 3, 2))))
    ids, weights = quantized(weights_from(cooked, old, p))
    across = np.cross(n, (0.0, 1.0, 0.0))
    across /= np.maximum(np.linalg.norm(across, axis=1), 1e-9)[:, None]
    # the part leaves the run of triangles, and comes back at its end
    cooked["indices"] = np.delete(cooked["indices"], np.arange(span.start, span.stop))
    for q in cooked["parts"]:
        if q["first"] > part["first"]:
            q["first"] -= part["count"]
    drop(cooked, old)
    first = len(cooked["positions"])
    for key, more in (("positions", p), ("normals", n), ("uvs", uv), ("joint_ids", ids), ("weights", weights),
                      ("tangents", np.column_stack((across, np.ones(len(across)))))):
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    part["first"], part["count"] = len(cooked["indices"]), tri.size
    cooked["indices"] = np.concatenate((cooked["indices"], (tri.ravel() + first).astype(np.uint32)))
    cooked["cage"] = (len(cooked["positions"]) - particles.size // 3, len(ROWS), CAGE, 1 + 2 * LAP[1])
    material = cooked["materials"][part["material"]]
    images.append((picture(), "png"))
    material["image"] = material["toon"]["shade_image"] = len(images) - 1
    material["toon"]["normal_image"] = material["toon"]["emissive_image"] = -1
    hide(cooked)
    print("skirt: %d pleats, %d vertices, %d triangles, a cage of %d" % (
        PLEATS, len(p), len(tri), particles.size // 3))
