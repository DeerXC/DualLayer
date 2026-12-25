"""cap.py - a peaked cap for a man of the sea (the look's [cap]; docs/DESIGN.md 6.7): a dark band round the head, a white
crown wider than it, a black peak over the brow and a small badge.

It sits on the skull of the figure: the band is an ellipse round what the head has at that height, and the hair that would come
through the band or the crown is pressed in under them. It is a rigid thing on the head's joint.
"""
import dataclasses
import io

import numpy as np
from PIL import Image

from collar import facing

AROUND = 48
TILES = ("band", "crown", "peak", "badge")


@dataclasses.dataclass(frozen=True)
class Cap:
    """The table [cap] of a look: metres at rest, sRGB colours."""
    height: float                   # of the band's lower edge
    middle: float                   # its z
    half: tuple                     # half its width, half its length
    tilt: float                     # degrees: lower ahead than behind
    band: tuple
    crown: tuple
    peak: tuple
    badge: tuple
    locks: tuple = (1.0, 1.0)       # shares of their length the locks under the cap keep: before the ears, at the nape


#       share of the band, metres over its lower edge, share of `front` ahead
PROFILE = {"band": ((0.96, 0.004), (1.0, 0.0), (1.0, 0.034)),
           "crown": ((1.0, 0.034), (1.10, 0.044), (1.17, 0.056), (1.18, 0.063), (1.14, 0.070), (0.90, 0.076), (0.5, 0.079), (0.0, 0.080))}
RISE = 0.35                         # the crown stands this much higher ahead than its profile, and lower behind
CORD = ((1.0, 0.0035), (1.022, 0.0065), (1.0, 0.0095))   # round the foot of the band, of the badge's colour
PEAK = (62.0, 0.044, 0.024)         # degrees to each side, metres ahead, metres down


def grid(rows, columns, closed):
    """The triangles of a net of rows and columns."""
    r, c = np.mgrid[0:rows - 1, 0:columns if closed else columns - 1]
    a, b = r * columns + c, r * columns + (c + 1) % columns
    return np.concatenate([np.column_stack([k.ravel() for k in t]) for t in ((a, a + columns, b), (b, a + columns, b + columns))])


def lathe(cut, profile):
    """A shape turned about the upright axis, its places before the tilt."""
    turn = np.linspace(0, 2 * np.pi, AROUND, endpoint=False)
    rows = []
    for share, up in profile:
        over = max(up - PROFILE["band"][-1][1], 0.0)
        rows.append(np.column_stack((share * cut.half[0] * np.sin(turn), up + RISE * over * min(share, 1.0) * np.cos(turn), share * cut.half[1] * np.cos(turn))))
    return np.concatenate(rows), grid(len(rows), AROUND, True)


def peak(cut):
    """The peak: a crescent from the band's lower edge ahead and down, a sheet with an upper and a lower side."""
    wide, ahead, down = PEAK
    turn = np.radians(np.linspace(-wide, wide, 25))
    out = np.cos(turn / np.radians(wide) * np.pi / 2) ** 0.7
    rows = []
    for t in np.linspace(0, 1, 5):
        reach = t * out * ahead
        rows.append(np.column_stack(((cut.half[0] + 0.3 * reach) * np.sin(turn), 0.004 - down * (t * out) ** 1.3, cut.half[1] * np.cos(turn) + reach)))
    upper = np.concatenate(rows)
    net = grid(5, 25, False)
    return upper, net


def tilted(cut, p):
    a = np.radians(cut.tilt)
    y, z = p[:, 1], p[:, 2]
    return np.column_stack((p[:, 0], cut.height + y * np.cos(a) - z * np.sin(a), cut.middle + y * np.sin(a) + z * np.cos(a)))


def upright(cut, p):
    """The other way round from tilted."""
    a = np.radians(cut.tilt)
    y, z = p[:, 1] - cut.height, p[:, 2] - cut.middle
    return np.column_stack((p[:, 0], y * np.cos(a) + z * np.sin(a), -y * np.sin(a) + z * np.cos(a)))


def press(cut, p):
    """The places of the hair `p` pressed in under the cap: over the lower edge of the band nothing is wider than 0.95 of it, nor
    higher than the crown; under it the locks are shortened; just under the edge the hair goes in little by little."""
    q = upright(cut, p)
    back = np.clip((0.02 - q[:, 2]) / 0.05, 0, 1)                   # from just before the ears
    q[:, 1] = np.where(q[:, 1] < 0, q[:, 1] * (cut.locks[0] + (cut.locks[1] - cut.locks[0]) * back), q[:, 1])
    wide = np.hypot(q[:, 0] / cut.half[0], q[:, 2] / cut.half[1])
    t = np.clip((q[:, 1] + 0.012) / 0.012, 0, 1)                    # from 12 mm under the edge
    most = 0.95 - 0.25 * np.clip((q[:, 1] - 0.03) / 0.04, 0, 1)
    share = np.where(wide > most, most / np.maximum(wide, 1e-9), 1.0)
    q[:, [0, 2]] *= (1 + (share - 1) * t)[:, None]
    q[:, 1] = np.where(q[:, 1] > 0.05, 0.05 + 0.2 * np.minimum(q[:, 1] - 0.05, 0.05), q[:, 1])
    return tilted(cut, q).astype(p.dtype)


def picture(cut, shade):
    """Four tiles of one colour each; `shade`: as they are out of the light, a cooler half."""
    row = [np.array(getattr(cut, name), float) * ((0.62, 0.62, 0.74) if shade else (1, 1, 1)) for name in TILES]
    data = io.BytesIO()
    Image.fromarray(np.repeat(np.repeat(np.round(np.array(row))[None].astype(np.uint8), 16, 0), 16, 1)).save(data, "PNG")
    return data.getvalue()


def add(cooked, images, cut):
    """Presses the hair and puts the cap on the head: one part, one material, two images."""
    import cook
    for p in cooked["parts"]:
        if "HAIR" in cooked["materials"][p["material"]]["name"]:
            taken = np.unique(cooked["indices"][p["first"]:p["first"] + p["count"]])
            cooked["positions"][taken] = press(cut, cooked["positions"][taken])
    front = PROFILE["band"][1][0] * cut.half[1]
    turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    disc = np.column_stack((0.011 * np.sin(turn), 0.019 + 0.013 * np.cos(turn), np.full(16, front + 0.0015)))
    badge = np.concatenate((disc, [[0.0, 0.019, front + 0.004]])), np.array([[k, (k + 1) % 16, 16] for k in range(16)])
    sheet, net = peak(cut)
    pieces = []
    for name, (p, tri), out in (("band", lathe(cut, PROFILE["band"]), None), ("crown", lathe(cut, PROFILE["crown"]), None),
                                ("badge", lathe(cut, CORD), None), ("peak", (sheet, net), (0, 1, 0.4)), ("peak", (sheet - (0, 0.002, 0), net), (0, -1, -0.4)),
                                ("badge", badge, (0, 0, 1))):
        if out is None:                                             # away from the axis, and up
            middle = p[tri].mean(1)
            out = np.column_stack((middle[:, 0], np.full(len(middle), 0.02), middle[:, 2]))
        tri, n = facing(p, tri, np.asarray(out, float))
        pieces.append((tilted(cut, p), tri, tilted(cut, n) - (0, cut.height, cut.middle), TILES.index(name)))
    first = np.cumsum([0] + [len(q[0]) for q in pieces])
    p, n = (np.concatenate([q[k] for q in pieces]) for k in (0, 2))
    tri = np.concatenate([q[1] + k for q, k in zip(pieces, first)])
    uv = np.concatenate([np.full((len(q[0]), 2), ((q[3] + 0.5) / len(TILES), 0.5)) for q in pieces])
    head = [j["name"] for j in cooked["joints"]].index("head")
    ids, weights = np.zeros((len(p), 4), np.uint8), np.zeros((len(p), 4), np.uint8)
    ids[:, 0], weights[:, 0] = head, 255
    side = np.cross(n, (0.0, 0.6, 0.8)) + (1e-6, 0, 0)
    side /= np.linalg.norm(side, axis=1)[:, None]
    images += [(picture(cut, False), "png"), (picture(cut, True), "png")]
    source = next(m for m in cooked["materials"] if "Tops" in m["name"])
    toon = {**source["toon"], "shade_image": len(images) - 1, "shade": [1.0, 1.0, 1.0], "normal_image": -1, "emissive_image": -1, "outline_image": -1}
    cooked["materials"].append({**source, "name": "Cap", "image": len(images) - 2, "factor": [1.0, 1.0, 1.0, 1.0], "alpha": cook.OPAQUE,
                                "toon": toon, "double": True})
    cooked["parts"].append({"material": len(cooked["materials"]) - 1, "first": len(cooked["indices"]), "count": tri.size})
    cooked["indices"] = np.concatenate((cooked["indices"], (tri.ravel() + len(cooked["positions"])).astype(np.uint32)))
    for key, more in (("positions", p), ("normals", n), ("uvs", uv), ("joint_ids", ids), ("weights", weights),
                      ("tangents", np.column_stack((side, np.ones(len(p)))))):
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    print("cap: %d vertices, %d triangles" % (len(p), len(tri)))
