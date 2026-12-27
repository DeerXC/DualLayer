"""skirt.py - the pleated skirt, made anew in place of VRoid's (cook.py --skirt; docs/DESIGN.md 6.7).

VRoid's skirt is a cone of 60 columns with shallow waves: 6 rows of particles, too few to fold over a raised thigh, and
no cloth in the waves to give when the thigh comes up, so it bunched at the hip. This one is cut as the real garment is:
knife pleats (24 on Nagi's), all turned the same way, each a face as wide as its share of the round, a fold under the next pleat
and the way back up to the next crease. The round of cloth is then half as long again as the round of the hem, and a
raised thigh opens the pleats instead of pulling the skirt along.

The outline is fitted to the figure: at the waist it is VRoid's own band, at the hem an ellipse, between them the
larger of a straight fall and the body with room for the pleats. The weights of VRoid's skirt are taken over by place,
smoothed; the game tells the waistband from the rest by them (render/Skirt.h). The picture is painted here too: the cloth's
colour, the stripe, and the shade that is always there, under each crease and on the way back.
The measures are each person's own, in the table [skirt] of their look (Cut). A dress is cut through at the waist first
(parting.py): the bodice stays VRoid's, the skirt under it is this one, its waistband over the seam.
"""
import dataclasses
import io

import numpy as np
from PIL import Image

import parting
from carry import quantized

BAND = 2                            # rows of quads that are the waistband: flat, and carried by the hips (render/Skirt.cpp)
FACE = (0.0, 0.5)                   # columns of a face from its crease, shares of a pleat's part of the round; the last is the fold
WAY = 0.020                         # metres round a place over which VRoid's weights are averaged

CELL = 96                           # texels across a pleat, from crease to crease, the way back included
BACK = 24                           # of them the way back
TALL = 1024


@dataclasses.dataclass(frozen=True)
class Cut:
    """How one person's skirt is cut: the table [skirt] of the look (data/character/NAME.toml), which says what each is."""
    cloth: str                      # a part of the material's name
    pleats: int
    columns: int                    # of the cage; the game's reach round the skirt is counted in them (48)
    rows: tuple                     # metres up, from the top of the waistband to the hem
    lap: tuple                      # how much of a pleat lies under the next one: at the band, at the hem
    depth: tuple                    # metres from the crease in to the fold, at the band and at the hem
    hem: tuple                      # metres: half its width, its depth ahead and behind, and its middle's z
    hidden: tuple                   # metres: the body taken out from here up to here, and how far aside
    clear: float                    # metres between the body and the fold
    colour: tuple                   # sRGB
    stripe: tuple                   # sRGB
    stripes: tuple                  # metres up: from, to
    under: float                    # what is left of the light under the next crease
    crease: float                   # and the light on the pressed edge
    waves: tuple = ()               # lines of waves over the pleats, each [count round, metres up, tall, thick, sRGB]
    waist: float = 0.0              # metres: a dress is cut through here, and the skirt sewn on (0: the cloth is a skirt)


def read_cut(table):
    """The Cut of a look's table [skirt]."""
    try:
        return Cut(**{k: tuple(v) if isinstance(v, list) else v for k, v in table.items()})
    except TypeError as e:
        raise ValueError("[skirt]: %s" % str(e).replace("Cut.__init__() ", ""))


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


def outline(cut, skirt, body):
    """Radii (rows, 360) of the creases, a degree apart, and the z of the axis they stand round at each row: the waist lies ahead
    of the middle of the hem, and turns taken round one axis crowded the pleats at the small of the back."""
    turns = np.radians(np.arange(360.0))
    held = np.concatenate([q[np.abs(q[:, 1] - cut.rows[BAND]) < 0.02] for q in (skirt, body)])
    middle = 0.5 * (held[:, 2].min() + held[:, 2].max())
    band = ellipse(turns, np.abs(held[:, 0]).max(), held[:, 2].max() - middle, held[:, 2].max() - middle)
    band = round_smooth(np.maximum(band, widest(held, cut.rows[BAND], middle, turns) + 0.003), 40)
    radii, axis = [], []
    for y in cut.rows:
        t = np.clip((cut.rows[BAND] - y) / (cut.rows[BAND] - cut.rows[-1]), 0, 1)
        z = middle + (cut.hem[3] - middle) * t
        fall = band + (ellipse(turns, *cut.hem[:3]) - band) * t ** 0.85
        depth = cut.depth[0] + (cut.depth[1] - cut.depth[0]) * t
        need = widest(body, y, z, turns) + cut.clear + depth if t > 0 else 0.0
        radii.append(round_smooth(np.maximum(fall, need), 40) if t > 0 else band)
        axis.append(z)
    return np.array(radii), np.array(axis)


def columns():
    """Per column of a pleat: its share of the way to the next crease, of the lap, of the depth."""
    return [(f, 0.0, f * 0.45) for f in FACE] + [(1.0, 1.0, 1.0)]


def sheet(cut, skirt, body):
    """The places (rows, columns, 3) of the cage."""
    radii, axis = outline(cut, skirt, body)
    turns = np.radians(np.arange(361.0))
    grid = []
    for k, y in enumerate(cut.rows):
        r = np.append(radii[k], radii[k][0])
        ring = np.column_stack((r * np.sin(turns), r * np.cos(turns)))
        gone = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))))
        t = np.clip((cut.rows[BAND] - y) / (cut.rows[BAND] - cut.rows[-1]), 0, 1)
        lap, depth = cut.lap[0] + (cut.lap[1] - cut.lap[0]) * t, cut.depth[0] + (cut.depth[1] - cut.depth[0]) * t
        if k <= BAND:
            lap, depth = 0.0, 0.0
        row = []
        for pleat in range(cut.pleats):
            for c, (share, under, deep) in enumerate(columns()):
                at = (share if k > BAND else c / 3) + under * lap
                turn = np.interp((pleat + at) / cut.pleats % 1.0 * gone[-1], gone, turns)
                radius = np.interp(turn, turns, r) - deep * depth
                row.append((radius * np.sin(turn), y, radius * np.cos(turn) + axis[k]))
        grid.append(row)
    return np.array(grid)


def cage(cut, skirt, body):
    """The cage the pleats hang on (render/Skirt.h): the outline without its folds, a crease and the middle of a face a pleat, row
    by row; and the triangles that say which way is out."""
    radii, axis = outline(cut, skirt, body)
    turns = np.radians(np.arange(361.0))
    out = []
    for k, y in enumerate(cut.rows):
        r = np.append(radii[k], radii[k][0])
        ring = np.column_stack((r * np.sin(turns), r * np.cos(turns)))
        gone = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))))
        turn = np.interp(np.arange(cut.columns) / cut.columns * gone[-1], gone, turns)
        radius = np.interp(turn, turns, r)
        out.append(np.column_stack((radius * np.sin(turn), np.full(cut.columns, y), radius * np.cos(turn) + axis[k])))
    return np.array(out)


def faces(cut, grid):
    """The drawn mesh: each face and each way back a strip of its own, so a crease is sharp. Places, uvs, triangles, and
    per vertex its row and column in the grid."""
    rows, across = grid.shape[:2]
    per = len(FACE) + 1
    p, n, uv, tri = [], [], [], []
    for pleat in range(cut.pleats):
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
                        halves = ((a, d, b), ((r, c), (r + 1, c), (r, c + 1))), ((b, d, e), ((r, c + 1), (r + 1, c), (r + 1, c + 1)))
                        if strip is back:
                            halves = ((a, d, e), ((r, c), (r + 1, c), (r + 1, c + 1))), ((a, e, b), ((r, c), (r + 1, c + 1), (r, c + 1)))
                        for corners, keys in halves:
                            f = np.cross(corners[1] - corners[0], corners[2] - corners[0])
                            for key in keys:
                                normal[key] += f
                            tri.append([start + q[0] * wide + q[1] for q in keys])
                normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
                if cut.waist > 0 and top == 0:                      # sewn on a bodice the band is as round as that is
                    ring = grid[BAND]
                    middle, breadth, deep = ring[:, 2].min() + np.ptp(ring[:, 2]) / 2, np.ptp(ring[:, 0]) / 2, np.ptp(ring[:, 2]) / 2
                    even = (at - (0, 0, middle)) * (breadth ** -2, 0, deep ** -2)
                    normal = even / np.linalg.norm(even, axis=2, keepdims=True) * np.sign(np.sum(even * normal))
                p += list(at.reshape(-1, 3))
                n += list(normal.reshape(-1, 3))
                uv += [((pleat * CELL + u) / (cut.pleats * CELL), (cut.rows[0] - cut.rows[r]) / (cut.rows[0] - cut.rows[-1]))
                       for r in range(top, low + 1) for _, u in strip]
    p, n, tri = np.array(p), np.array(n), np.array(tri)
    out = p * (1, 0, 1) - (0, 0, cut.hem[3])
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


def sewn_on(cooked, dense, band):
    """The weights of a skirt sewn on a dress: the rows `band` go with the bodice alone, whatever joint carries it there, and
    every row under them with the skirt's springs alone. VRoid's own run from the one into the other over half the skirt,
    and the game takes a row that the springs carry little of for the waistband (render/Skirt.h)."""
    swings = [j["joint"] for spring in cooked["springs"] if spring["name"] == "Skirt" for j in spring["joints"]]
    out = np.zeros_like(dense)
    out[:, swings] = dense[:, swings]
    out[band] = dense[band] - out[band]
    out[~band, swings[0]] += 1e-6                                   # a row that no spring carries yet
    return out / out.sum(1, keepdims=True)


def crest(turn, count, height, tall):
    """The height of a line of `count` waves round the body, each with a round crest `tall` metres over its trough; `turn`: 0 .. 1."""
    return height + tall * (0.5 + 0.5 * np.cos(2 * np.pi * turn * count))


def picture(cut):
    """The skirt's picture: a column of CELL texels a pleat, the band and the hem as the rows lie."""
    linear = lambda c: (np.array(c, float) / 255) ** 2.2
    y = cut.rows[0] - (np.arange(TALL) + 0.5) / TALL * (cut.rows[0] - cut.rows[-1])
    t = np.clip((cut.rows[BAND] - y) / (cut.rows[BAND] - cut.rows[-1]), 0, 1)[:, None]
    x = np.arange(CELL) + 0.5
    face = CELL - BACK
    lap = (cut.lap[0] + (cut.lap[1] - cut.lap[0]) * t) / (1 + cut.lap[0] + (cut.lap[1] - cut.lap[0]) * t)
    hidden = face * (1 - lap)                                       # texels from the crease to where the next one covers
    u = np.broadcast_to(x[None], (TALL, CELL))
    shade = 1 - (1 - cut.under) * np.clip((u - hidden + 4 + 10 * t) / (4 + 10 * t), 0, 1) ** 1.5
    shade = np.where(u < face, shade, cut.under * 0.9)
    shade = shade * (1.05 - 0.10 * np.clip(u / face, 0, 1))         # the face turns from the light toward its fold
    shade = np.where(u < 7, 1 + (cut.crease - 1) * np.clip((7 - u) / 4, 0, 1), shade)
    band = y[:, None] > cut.rows[BAND]
    seam = np.abs(y[:, None] - cut.rows[BAND]) < 0.0012
    shade = np.where(band, 1.06, shade)
    shade = np.where(seam, 0.55, shade)
    colour = np.broadcast_to(linear(cut.colour), (TALL, CELL, 3)).copy()
    for low, high in cut.stripes:
        edge = np.clip(np.minimum(y - low, high - y) / 0.0004 + 0.5, 0, 1)[:, None, None]
        colour = colour * (1 - edge) + linear(cut.stripe) * edge
    whole = np.tile(colour, (1, cut.pleats, 1))
    # a line runs on over the pleats as they lie closed: what is under the next one goes on with it
    turn = (np.arange(cut.pleats)[None, :, None] + np.minimum(u / hidden, 1.15)[:, None, :]).reshape(TALL, -1) / cut.pleats
    for count, height, tall, thick, tint in cut.waves:
        off = np.abs(y[:, None] - crest(turn + 1.4 * height, count, height, tall))
        whole += (linear(tint) - whole) * np.clip((thick - off) / 0.002 + 0.5, 0, 1)[..., None]
    whole = np.clip(whole * np.tile(shade, (1, cut.pleats))[..., None], 0, 1)
    data = io.BytesIO()
    Image.fromarray(np.round(255 * whole ** (1 / 2.2)).astype(np.uint8)).save(data, "PNG")
    return data.getvalue()


def hide(cut, cooked):
    """Takes out the triangles of the body that the skirt covers in every pose (Cut.hidden): in the fold of a raised hip the skin
    comes up as high as the waistband, and no shape of the skirt is outside it there."""
    low, high, wide = cut.hidden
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


def replace(cooked, images, cut):
    """Puts the pleated skirt in the place of the cloth `cut` names, or of what hangs under the waist of a dress."""
    part = parting.part_of(cooked, cut.cloth)
    if cut.waist > 0:
        part = parting.part_at(cooked, part, cut.waist, "Skirt")
    span = slice(part["first"], part["first"] + part["count"])
    old = np.unique(cooked["indices"][span])
    body = np.unique(np.concatenate([cooked["indices"][q["first"]:q["first"] + q["count"]] for q in cooked["parts"]
                                     if cooked["materials"][q["material"]]["body"]]))
    grid = sheet(cut, cooked["positions"][old].astype(float), cooked["positions"][body].astype(float))
    p, n, uv, tri = faces(cut, grid)
    particles = cage(cut, cooked["positions"][old].astype(float), cooked["positions"][body].astype(float))
    p = np.concatenate((p, particles.reshape(-1, 3)))                # the cage's vertices follow the drawn ones
    way = particles.reshape(-1, 3) * (1, 0, 1) - (0, 0, cut.hem[3])
    n = np.concatenate((n, way / np.linalg.norm(way, axis=1)[:, None]))
    uv = np.concatenate((uv, np.zeros((particles.size // 3, 2))))
    dense = weights_from(cooked, old, p)
    if cut.waist > 0:
        dense = sewn_on(cooked, dense, p[:, 1] > cut.rows[BAND] - 1e-6)
    ids, weights = quantized(dense)
    across = np.cross(n, (0.0, 1.0, 0.0))
    across /= np.maximum(np.linalg.norm(across, axis=1), 1e-9)[:, None]
    # the part leaves the run of triangles, and comes back at its end
    cooked["indices"] = np.delete(cooked["indices"], np.arange(span.start, span.stop))
    for q in cooked["parts"]:
        if q["first"] > part["first"]:
            q["first"] -= part["count"]
    parting.drop(cooked, old)
    first = len(cooked["positions"])
    for key, more in (("positions", p), ("normals", n), ("uvs", uv), ("joint_ids", ids), ("weights", weights),
                      ("tangents", np.column_stack((across, np.ones(len(across)))))):
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    part["first"], part["count"] = len(cooked["indices"]), tri.size
    cooked["indices"] = np.concatenate((cooked["indices"], (tri.ravel() + first).astype(np.uint32)))
    cooked["cage"] = (len(cooked["positions"]) - particles.size // 3, len(cut.rows), cut.columns, 1 + 2 * cut.lap[1])
    material = cooked["materials"][part["material"]]
    images.append((picture(cut), "png"))
    material["image"] = material["toon"]["shade_image"] = len(images) - 1
    material["toon"]["normal_image"] = material["toon"]["emissive_image"] = -1
    hide(cut, cooked)
    print("skirt: %d pleats, %d vertices, %d triangles, a cage of %d" % (
        cut.pleats, len(p), len(tri), particles.size // 3))
