"""carry.py - what the traveller carries: the instant camera at her hip on a strap across the body (docs/DESIGN.md 6.7),
added to the cooked character by cook.py --camera.

The strap. A strap under tension takes the shortest way round the body, so in the plane it lies in it is the convex hull
of the body's section: it touches the shoulder, the chest and the hip and spans the hollows between them. The plane
holds the line from the left shoulder to the right hip and the axis from back to front. Two sections are taken, one at
each edge of the strap, so each edge lies on the body by itself and the strap leans with the surface.
Every point of it is bound to the joints of the nearest cloth of the torso (the skirt's and the sleeve's own small joints
counted as the hip's and the shoulder's), averaged along the strap, so it bends with the back and slides nowhere.

The camera. A rigid body of boxes and a lens, held by one new joint at the strap's lug behind the right hip, which is a
spring of one bone (VRMC_springBone, as the hair is): it swings a little late in the run and settles after a stop. It
hangs on the back of the hip, clear of the arm's swing at the side and of the thigh's in front.

The colours are cells of one small picture, so the whole prop is one material and one draw.
"""
import io
import struct
import zlib

import numpy as np
from PIL import Image

WIDTH = 0.026                       # metres: the strap
THICK = 0.003
CLEAR = 0.005                       # metres between the cloth and the strap
SKIRT_CLEAR = 0.012                 # and round the hip, where the skirt's cloth moves under it
SHOULDER = (-0.088, 1.36)           # x, y of the line it lies along, seen from the front: the left shoulder
HIP = (0.135, 1.030)                # and the right hip
POINTS = 96                         # along the strap
LUG = np.array((0.058, 1.030))      # x, y the camera hangs from, at the back
FACING = (0.30, 0.0, -1.0)          # the way the lens looks as it hangs: back and out
SIZE = np.array((0.105, 0.085, 0.046))   # metres: the camera's body, across, up, deep

#           base               shade (sRGB, 0 .. 255)
COLOURS = {"strap": ((186, 92, 68), (146, 78, 76)), "edge": ((140, 62, 48), (108, 54, 54)),
           "shell": ((250, 240, 222), (200, 188, 186)), "dark": ((58, 58, 68), (40, 40, 52)),
           "glass": ((70, 92, 122), (34, 44, 70)), "metal": ((196, 192, 186), (140, 134, 142))}
CELL = 8                            # pixels: a colour's square in the picture


def palette(row):
    """The picture of the colours (row 0) or of their shades (row 1): a PNG, one square a colour."""
    line = b"".join(bytes(c[row]) * CELL for c in COLOURS.values())
    height = CELL

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(COLOURS) * CELL, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress((b"\0" + line) * height)) + chunk(b"IEND", b""))


def cell(name):
    """The uv in the middle of a colour's square."""
    return (list(COLOURS).index(name) + 0.5) / len(COLOURS), 0.5


class Mesh:
    """Triangles with their own corners' normals, clockwise seen from outside."""

    def __init__(self):
        self.p, self.n, self.uv, self.i = [], [], [], []

    def quad(self, corners, colour, normals=None):
        """Four corners in turn; the winding is chosen so that the face looks along its normal."""
        c = np.asarray(corners, float)
        flat = np.cross(c[1] - c[0], c[2] - c[0])
        flat = flat / max(np.linalg.norm(flat), 1e-12)
        if normals is None:
            normals = [flat] * 4
        first = len(self.p)
        self.p += list(c)
        self.n += list(np.asarray(normals, float))
        self.uv += [cell(colour)] * 4
        # the game's clockwise front in a left-handed world is cross(b - a, c - a) along the normal
        order = (0, 1, 2, 0, 2, 3) if np.dot(flat, np.mean(normals, axis=0)) > 0 else (0, 2, 1, 0, 3, 2)
        self.i += [first + k for k in order]

    def box(self, centre, size, colour, bevel=0.0):
        """A box; with `bevel`, its four edges along z cut at 45 degrees and rounded in the light."""
        c, h = np.asarray(centre, float), np.asarray(size, float) / 2
        x, y, b = h[0], h[1], bevel
        ring = [(x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b), (-x + b, -y), (x - b, -y)]
        if b == 0.0:
            ring = [(x, -y), (x, y), (-x, y), (-x, -y)]
        self.prism(c, ring, h[2], colour, smooth=False)

    def prism(self, c, ring, depth, colour, smooth, cap=None):
        """The ring (x, y round z) from -depth to depth along z with both caps."""
        n = len(ring)
        for k in range(n):
            a, b = np.array(ring[k]), np.array(ring[(k + 1) % n])
            out = np.array((b[1] - a[1], a[0] - b[0]))
            out /= np.linalg.norm(out)
            na = nb = (*out, 0)
            if smooth:
                na, nb = (*(a / np.linalg.norm(a)), 0), (*(b / np.linalg.norm(b)), 0)
            self.quad([c + (*a, -depth), c + (*b, -depth), c + (*b, depth), c + (*a, depth)], colour, [na, nb, nb, na])
        for side in (-1, 1):
            for k in range(1, n - 1, 2):
                q = [ring[0], ring[k], ring[k + 1], ring[(k + 2) % n]]
                self.quad([c + (*v, side * depth) for v in q], cap or colour, [(0, 0, side)] * 4)

    def lens(self, centre, radius, depth, colour, cap=None):
        turn = np.linspace(0, 2 * np.pi, 21)[:-1]
        self.prism(np.asarray(centre, float), [(radius * np.cos(a), radius * np.sin(a)) for a in turn], depth, colour,
                   smooth=True, cap=cap)


def camera():
    """The instant camera in its own axes: x across, y up, +z out of the lens, the lug (the origin) at its top's middle."""
    m = Mesh()
    w, h, d = SIZE
    down = -h / 2 - 0.006
    m.box((0, down, 0), (w, h, d), "shell", 0.010)
    m.box((0, down - 0.012, d / 2 + 0.004), (w * 0.86, h * 0.52, 0.010), "dark", 0.006)      # the front plate
    m.box((0, down - h / 2 + 0.006, d / 2 + 0.006), (w * 0.80, 0.007, 0.016), "metal")        # the slot a photo leaves by
    m.box((0, down - h * 0.335, d / 2 + 0.0095), (w * 0.86, 0.005, 0.002), "strap")            # one stripe, the strap's red
    m.lens((0, down - 0.006, d / 2 + 0.012), 0.021, 0.012, "dark")
    m.lens((0, down - 0.006, d / 2 + 0.023), 0.0165, 0.003, "metal")
    m.lens((0, down - 0.006, d / 2 + 0.0265), 0.0125, 0.001, "glass")
    m.box((-w * 0.30, down + h * 0.32, d / 2 + 0.001), (0.026, 0.017, 0.006), "glass")        # the flash
    m.box((w * 0.32, down + h * 0.32, d / 2 + 0.001), (0.015, 0.013, 0.006), "dark")          # the finder
    m.box((w * 0.32, 0.002, 0), (0.026, 0.012, d * 0.7), "dark")                               # the finder's hump
    for side in (-1, 1):
        m.box((side * (w / 2 + 0.002), down + h * 0.30, 0), (0.006, 0.012, 0.014), "metal")     # the strap's lugs
    return m


def torso(cooked, images):
    """The cloth the strap lies on: the triangles (n, 3, 3) of the figure not carried by an arm, a leg, the head or the
    hair, and for each vertex its joints, the small ones of the cloth counted as the big one they hang on.
    What a texture makes clear is no cloth: VRoid's blouse carries the skirt of a coat that is not worn."""
    names = [j["name"] for j in cooked["joints"]]
    big = {"hips", "spine", "chest", "upperChest", "leftShoulder", "rightShoulder"}

    def bearer(k):
        while names[k] not in big and k > 0:
            k = cooked["joints"][k]["parent"]
            if names[k] in ("leftUpperArm", "rightUpperArm", "leftUpperLeg", "rightUpperLeg", "neck", "head"):
                return -1
        return k if names[k] in big else -1
    own = {n: k for k, n in enumerate(names) if n in big}
    of = np.array([bearer(k) if names[k] not in ("leftUpperArm", "rightUpperArm", "leftUpperLeg", "rightUpperLeg", "neck",
                                                 "head") else -1 for k in range(len(names))])
    kept = np.zeros((len(cooked["positions"]), len(names)))
    lost = np.zeros(len(kept))
    w = cooked["weights"].astype(float) / 255
    for c in range(4):
        to = of[cooked["joint_ids"][:, c]]
        np.add.at(kept, (np.nonzero(to >= 0)[0], to[to >= 0]), w[to >= 0, c])
        lost += np.where(to < 0, w[:, c], 0)
    tri = cooked["indices"].reshape(-1, 3)
    tri = tri[(lost[tri] < 0.5).all(1) & seen(cooked, images)]
    return tri, kept, own


def seen(cooked, images):
    """For each triangle, whether its material's texture covers its middle."""
    out = np.ones(len(cooked["indices"]) // 3, bool)
    for part in cooked["parts"]:
        material = cooked["materials"][part["material"]]
        if material["alpha"] == 0 or material["image"] < 0:
            continue
        alpha = np.asarray(Image.open(io.BytesIO(images[material["image"]][0])).convert("RGBA"))[..., 3]
        run = slice(part["first"] // 3, (part["first"] + part["count"]) // 3)
        uv = cooked["uvs"][cooked["indices"].reshape(-1, 3)[run]].mean(1) % 1.0
        out[run] = alpha[(uv[:, 1] * alpha.shape[0]).astype(int), (uv[:, 0] * alpha.shape[1]).astype(int)] > 127
    return out


def hull(points):
    """The convex hull of 2D points, counter-clockwise (Andrew's monotone chain)."""
    pts = sorted(map(tuple, points))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) -
                                    (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(pts) + half(pts[::-1]))


def section(corners, origin, along, normal, shift):
    """The hull of the triangles' section by the plane at `shift` along `normal`, clear of the cloth, its corners eased as
    a strap's stiffness does: POINTS places evenly along it, (POINTS, 2) in the plane's axes (z to the front, along the
    line), beginning straight ahead of the plane's origin."""
    d = (corners - origin) @ normal - shift
    cut = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        over = (d[:, a] < 0) != (d[:, b] < 0)
        t = d[over, a] / (d[over, a] - d[over, b])
        cut.append(corners[over, a] + t[:, None] * (corners[over, b] - corners[over, a]))
    cut = np.concatenate(cut) - origin
    ring = hull(np.stack((cut[:, 2], cut @ along), 1))
    low, high = ring[:, 1].min(), ring[:, 1].max()
    ring = evenly(ring, 4 * POINTS)
    for _ in range(12):
        ring = (np.roll(ring, 1, 0) + 2 * ring + np.roll(ring, -1, 0)) / 4
    out = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    out = np.stack((out[:, 1], -out[:, 0]), 1) / np.linalg.norm(out, axis=1)[:, None]     # the hull runs counter-clockwise
    hip = np.clip(1 - (ring[:, 1] - low) / (0.22 * (high - low)), 0, 1)[:, None]
    ring = ring + out * (CLEAR + (SKIRT_CLEAR - CLEAR) * hip)
    ahead = np.argmin(np.abs(np.arctan2(ring[:, 1], ring[:, 0])))
    return evenly(np.roll(ring, -ahead, 0), POINTS)


def evenly(ring, count):
    """`count` places at even lengths along the closed line `ring`, from its first."""
    closed = np.vstack((ring, ring[:1]))
    far = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))))
    at = np.linspace(0, far[-1], count, endpoint=False)
    return np.stack([np.interp(at, far, closed[:, c]) for c in (0, 1)], 1)


def strap(cooked, images):
    """The strap's mesh and its vertices' joints and weights, and the place on it the camera hangs from."""
    tri, kept, _ = torso(cooked, images)
    corners = cooked["positions"][tri]
    top, low = np.array((*SHOULDER, 0.0)), np.array((*HIP, 0.0))
    origin = (top + low) / 2
    along = (top - low) / np.linalg.norm(top - low)
    ahead = np.array((0.0, 0.0, 1.0))
    normal = np.cross(ahead, along)
    edges = [origin + s[:, :1] * ahead + s[:, 1:] * along + side * normal for side in (-WIDTH / 2, WIDTH / 2)
             for s in [section(corners, origin, along, normal, side)]]
    middle = (edges[0] + edges[1]) / 2
    # each place's joints: those of the nearest cloth, averaged over its neighbours along the strap
    used = np.unique(tri)
    cloth = cooked["positions"][used]
    near = used[[int(np.argmin(((cloth - p) ** 2).sum(1))) for p in middle]]
    w = kept[near] / np.maximum(kept[near].sum(1, keepdims=True), 1e-6)
    for _ in range(6):
        w = (np.roll(w, 1, 0) + 2 * w + np.roll(w, -1, 0)) / 4
    m, bound = Mesh(), []
    tangent = np.roll(middle, -1, 0) - np.roll(middle, 1, 0)
    out = np.cross(edges[1] - edges[0], tangent)
    out /= np.linalg.norm(out, axis=1)[:, None]
    out *= np.sign((out * (middle - middle.mean(0))).sum(1))[:, None]
    a0, b0 = edges
    a1, b1 = a0 + THICK * out, b0 + THICK * out
    side = (b0 - a0) / np.linalg.norm(b0 - a0, axis=1)[:, None]
    for k in range(POINTS):
        n = (k + 1) % POINTS
        for q, colour, normals in (((a1, b1), "strap", (out, out)), ((a0, a1), "edge", (-side, -side)),
                                   ((b0, b1), "edge", (side, side))):
            m.quad([q[0][k], q[0][n], q[1][n], q[1][k]], colour, [normals[0][k], normals[0][n], normals[1][n], normals[1][k]])
            bound += [k, n, n, k]
    back = middle[:, 2] < origin[2]
    lug = middle[back][np.argmin(((middle[back][:, :2] - LUG) ** 2).sum(1))]
    return m, w[bound], lug + (THICK / 2) * out[np.argmin(((middle - lug) ** 2).sum(1))]


def quantized(w):
    """The four heaviest joints of each row as ids and bytes that sum to 255."""
    ids = np.argsort(-w, axis=1)[:, :4]
    top = np.take_along_axis(w, ids, 1)
    b = np.floor(255 * top / top.sum(1, keepdims=True)).astype(int)
    b[:, 0] += 255 - b.sum(1)
    ids[b == 0] = 0
    return ids.astype(np.uint8), b.astype(np.uint8)


def add(cooked, images):
    """Adds the strap and the camera to the cooked character: a joint with its spring, a part, a material, two images."""
    import cook
    names = [j["name"] for j in cooked["joints"]]
    hips = names.index("hips")
    band, w, lug = strap(cooked, images)
    z = np.array(FACING) / np.linalg.norm(FACING)
    turn = np.array((np.cross((0, 1, 0), z), (0, 1, 0), z))           # rows: the camera's axes in the model's
    pivot = lug + z * (SIZE[2] / 2 + 0.004)
    rest = cook.bind_globals(cooked["joints"])
    world = np.eye(4)
    world[3, :3] = pivot
    parent = np.eye(4)
    parent[:, :3] = rest[hips][:, :3]
    local = world @ np.linalg.inv(parent)
    joint = len(names)
    cooked["joints"].append({"parent": hips, "name": "camera", "local": local[:, :3],
                             "inverse": np.linalg.inv(world)[:, :3]})
    body = camera()
    p = np.concatenate((np.array(band.p), np.array(body.p) @ turn + pivot))
    n = np.concatenate((np.array(band.n), np.array(body.n) @ turn))
    uv = np.concatenate((np.array(band.uv), np.array(body.uv)))
    i = np.concatenate((np.array(band.i), np.array(body.i) + len(band.p)))
    ids, weights = quantized(w)
    body_ids = np.zeros((len(body.p), 4), np.uint8)
    body_ids[:, 0] = joint
    body_w = np.zeros((len(body.p), 4), np.uint8)
    body_w[:, 0] = 255
    first = len(cooked["positions"])
    cooked["parts"].append({"material": len(cooked["materials"]), "first": len(cooked["indices"]), "count": len(i)})
    for key, more in (("positions", p), ("normals", n), ("uvs", uv), ("joint_ids", np.concatenate((ids, body_ids))),
                      ("weights", np.concatenate((weights, body_w)))):
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    # one flat colour a face: any tangent square to the normal will do
    side = np.where(np.abs(n[:, 1:2]) < 0.9, np.cross(n, (0.0, 1.0, 0.0)), np.cross(n, (1.0, 0.0, 0.0)))
    side /= np.linalg.norm(side, axis=1)[:, None]
    cooked["tangents"] = np.concatenate((cooked["tangents"], np.column_stack((side, np.ones(len(side))))))
    cooked["indices"] = np.concatenate((cooked["indices"], (i + first).astype(np.uint32)))
    images += [(palette(0), "png"), (palette(1), "png")]
    toon = {**cooked["materials"][-1]["toon"], "mtoon": True, "shade_image": len(images) - 1, "shade": [1.0, 1.0, 1.0],
            "shift": -0.05, "toony": 0.95, "normal_image": -1, "normal_scale": 1.0, "emissive_image": -1,
            "emissive": [0.0, 0.0, 0.0], "matcap_image": -1, "matcap": [0.0, 0.0, 0.0], "outline_image": -1,
            "tights_image": -1}
    cooked["materials"].append({"image": len(images) - 2, "factor": [1.0, 1.0, 1.0, 1.0], "alpha": cook.OPAQUE,
                                "cutoff": 0.5, "double": False, "shading": cook.CHARACTER, "toon": toon, "body": False})
    # the thighs hold it out of the legs; the spring is soft: it swings late, and its weight takes it back
    thighs = [k for k, c in enumerate(cooked["colliders"]) if cooked["joints"][c["joint"]]["name"] == "rightUpperLeg"]
    cooked["springs"].append({"name": "Camera", "centre": hips, "colliders": thighs, "joints": [
        {"joint": joint, "tail": [0.0, -float(SIZE[1]), 0.0], "hit_radius": 0.03, "stiffness": 0.3,
         "gravity_power": 0.35, "gravity_dir": [0.0, -1.0, 0.0], "drag": 0.2}]})
