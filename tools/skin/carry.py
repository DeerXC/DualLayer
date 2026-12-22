"""carry.py - what the traveller carries: the instant camera on her back on a strap across the body (docs/DESIGN.md 6.7),
added to the cooked character by cook.py --camera.

The strap. A strap under tension takes the shortest way round the body, so in the plane it lies in it is the convex hull
of the body's section: it touches the shoulder, the chest and the hip and spans the hollows between them. The plane
holds the line from the left shoulder to the right hip and the axis from back to front.
Across, it is a flat ribbon of one width, square to its way and to the body's normal under it (strap): cut by two planes
instead, its edges would stand far apart wherever the body is steep to them, as at the side of the hip.
Every point of it is bound to the joints of the nearest cloth of the torso (the skirt's and the sleeve's own small joints
counted as the hip's and the shoulder's), averaged along the strap, so it bends with the back and slides nowhere.
It is open: its two ends narrow into dark tabs that sit in the camera's lugs, and the last of each moves with the camera.

The camera. A rigid body held by one new joint of the lower back between its two lugs, which is a spring of one bone
(VRMC_springBone, as the hair is): it swings a little late in the run and settles after a stop. It is worn slid round
to the small of the back, as one does to run and climb: clear of the arm's swing, of the thigh and of the skirt; and it
leans as the cloth under it does. A second
joint at its bottom gives the skirt's cloth a capsule to stay behind (render/Cloth.cpp kCapsules).

The colours are cells of one small picture, so the whole prop is one material and one draw.
"""
import io
import struct
import zlib

import numpy as np
from PIL import Image

WIDTH = 0.024                       # metres: the strap
THICK = 0.003
CLEAR = 0.005                       # metres between the cloth and the strap
SKIRT_CLEAR = 0.014                 # and round the hip, where the skirt's cloth moves under it
SHOULDER = (-0.088, 1.36)           # x, y of the line it lies along, seen from the front: the left shoulder
HIP = (0.135, 1.030)                # and the right hip
POINTS = 96                         # along the strap
LUG = np.array((0.072, 1.115))      # x, y the camera hangs from: up the back from the hip, clear of the arm and the skirt
FACING = (0.20, 0.0, -1.0)          # the way the lens looks as it hangs: back and out
SIZE = np.array((0.098, 0.078, 0.038))   # metres: the camera's body, across, up, deep
OFF = 0.006                         # metres between the camera's back and the cloth under it
RING = np.array((0.057, -0.014))    # x, y of its two lugs from the joint between them: the rings the strap ends in
FOOT = (0.0, -0.064, 0.008)          # its bottom, a joint for the skirt's capsule from joint to joint
TAB = 0.050                         # metres: the end of the strap that narrows, darkens and moves with the camera
TAB_WIDTH = 0.012
BUCKLE = 0.17                       # metres down the chest from the shoulder: the slide the length is set by

#           base               shade (sRGB, 0 .. 255)
COLOURS = {"strap": ((168, 78, 62), (122, 58, 62)), "edge": ((140, 63, 54), (102, 48, 54)),
           "shell": ((226, 216, 200), (168, 158, 168)), "dark": ((46, 52, 74), (30, 34, 54)),
           "rubber": ((34, 36, 48), (22, 24, 36)), "glass": ((52, 76, 112), (26, 36, 62)),
           "glint": ((206, 222, 236), (120, 140, 170)), "metal": ((176, 174, 176), (112, 110, 124))}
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

    def loft(self, centre, rings, colour, cap=None):
        """A closed skin over rings of points [(x, y), ...] at depths z, back to front, its normals averaged over the
        faces round each corner, so an edge of several rings is lit as a round one; flat caps close it."""
        z = np.array([r[0] for r in rings])
        at = np.array([np.column_stack((r[1], np.full(len(r[1]), d))) for r, d in zip(rings, z)])
        rows, n = at.shape[:2]
        faces = np.zeros_like(at)
        for r in range(rows - 1):
            for k in range(n):
                a, b, c, d = at[r, k], at[r, (k + 1) % n], at[r + 1, (k + 1) % n], at[r + 1, k]
                f = np.cross(c - a, d - b)
                f *= np.sign(f @ ((a + b + c + d) / 4 - (0, 0, z.mean())) or 1.0)
                for q in ((r, k), (r, (k + 1) % n), (r + 1, (k + 1) % n), (r + 1, k)):
                    faces[q] += f
        faces /= np.maximum(np.linalg.norm(faces, axis=2, keepdims=True), 1e-12)
        c = np.asarray(centre, float)
        for r in range(rows - 1):
            for k in range(n):
                q = ((r, k), (r, (k + 1) % n), (r + 1, (k + 1) % n), (r + 1, k))
                self.quad([c + at[j] for j in q], colour, [faces[j] for j in q])
        for row, side in ((0, -1), (rows - 1, 1)):
            for k in range(1, n - 1, 2):
                self.quad([c + at[row, j] for j in (0, k, k + 1, (k + 2) % n)], cap or colour, [(0, 0, side)] * 4)

    def block(self, centre, size, colour, corner, edge, cap=None):
        """A rounded box: its four edges along z of radius `corner`, those round its front and back of radius `edge`."""
        w, h, d = np.asarray(size, float) / 2

        def ring(inset):
            r = max(corner - inset, 0.0005)
            turn = np.radians(np.arange(0, 360, 90)[:, None] + np.linspace(0, 90, 5)).ravel()
            sx, sy = np.sign(np.cos(turn.reshape(4, 5).mean(1))), np.sign(np.sin(turn.reshape(4, 5).mean(1)))
            middle = np.column_stack((sx * (w - inset - r), sy * (h - inset - r))).repeat(5, 0)
            return middle + r * np.column_stack((np.cos(turn), np.sin(turn)))
        bend = np.radians((90, 45, 0))
        rings = [(-d + edge * (1 - np.sin(np.pi / 2 - a)), ring(edge * (1 - np.cos(np.pi / 2 - a)))) for a in bend]
        self.loft(centre, rings + [(-z, r) for z, r in reversed(rings)], colour, cap)

    def round(self, centre, steps, colour, cap=None):
        """A turned shape: [(radius, z), ...] from back to front."""
        turn = np.linspace(0, 2 * np.pi, 25)[:-1]
        circle = np.column_stack((np.cos(turn), np.sin(turn)))
        self.loft(centre, [(z, r * circle) for r, z in steps], colour, cap)


def camera():
    """The instant camera in its own axes: x across, y up, +z out of the lens, the joint (the origin) between its lugs."""
    m = Mesh()
    w, h, d = SIZE
    y, f = -h / 2 + 0.006, d / 2                                       # the body's middle, and its front
    m.block((0, y, 0), (w, h, d), "shell", 0.014, 0.006)
    m.block((0, y - h * 0.30, f + 0.004), (w * 0.90, h * 0.34, 0.020), "dark", 0.006, 0.004)     # the step a photo leaves by
    m.block((0, y - h * 0.40, f + 0.0142), (w * 0.72, 0.005, 0.002), "rubber", 0.001, 0.0005)     # its slot
    m.block((0, y - h * 0.10, f + 0.0005), (w * 0.985, 0.006, 0.003), "strap", 0.001, 0.001)     # one stripe, the strap's red
    lens = (0, y + 0.004, f)
    m.round(lens, ((0.0270, -0.002), (0.0270, 0.006), (0.0255, 0.0075)), "dark")                  # the barrel, stepped
    m.round(lens, ((0.0225, 0.007), (0.0225, 0.0145), (0.0210, 0.0160)), "rubber")
    m.round(lens, ((0.0180, 0.0155), (0.0180, 0.0172), (0.0168, 0.0180)), "metal")
    m.round(lens, ((0.0145, 0.0175), (0.0140, 0.0186), (0.0100, 0.0196)), "glass")
    m.block((lens[0] - 0.0055, lens[1] + 0.0055, f + 0.0197), (0.006, 0.004, 0.001), "glint", 0.0015, 0.0003)
    m.block((-w * 0.33, y + h * 0.32, f + 0.001), (0.026, 0.015, 0.005), "metal", 0.003, 0.0015)  # the flash
    m.block((-w * 0.33, y + h * 0.32, f + 0.0036), (0.021, 0.010, 0.002), "glint", 0.002, 0.0008)
    m.block((w * 0.34, y + h * 0.32, f + 0.001), (0.016, 0.014, 0.005), "dark", 0.003, 0.0015)    # the finder
    m.block((w * 0.34, y + h * 0.32, f + 0.0036), (0.010, 0.008, 0.002), "glass", 0.002, 0.0008)
    m.block((w * 0.36, y + h * 0.02, f + 0.0015), (0.010, 0.010, 0.006), "strap", 0.004, 0.0015)  # the shutter
    m.block((0, y, -f), (w * 0.80, h * 0.78, 0.003), "dark", 0.006, 0.001)                        # the film's door
    for side in (-1, 1):
        m.block((side * (w / 2 + 0.002), RING[1], 0), (0.008, 0.009, 0.010), "metal", 0.002, 0.001)
        m.block((side * RING[0], RING[1], 0), (0.003, 0.012, 0.018), "metal", 0.001, 0.001)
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


def smooth(a, passes):
    """Rows averaged with their neighbours along an open line, its ends kept in place."""
    for _ in range(passes):
        a = np.concatenate((a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]))
    return a


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def strap(cooked, images):
    """The strap's mesh, its vertices' joints and weights (a column more than the figure has joints: the camera's), and
    the camera's place: its joint and its axes, as rows."""
    tri, kept, _ = torso(cooked, images)
    corners = cooked["positions"][tri]
    top, low = np.array((*SHOULDER, 0.0)), np.array((*HIP, 0.0))
    origin = (top + low) / 2
    along = unit(top - low)
    ahead = np.array((0.0, 0.0, 1.0))
    ring = section(corners, origin, along, np.cross(ahead, along), 0.0)
    ring = origin + ring[:, :1] * ahead + ring[:, 1:] * along
    used = np.unique(tri)
    cloth, normals = cooked["positions"][used], unit(cooked["normals"][used].astype(float))

    def near(p, count):
        return np.argsort(((cloth - p) ** 2).sum(1))[:count]
    # the camera: where the line passes the back of the hip, off the cloth there and leaning as it does
    back = np.nonzero(ring[:, 2] < origin[2])[0]
    at = back[np.argmin(((ring[back][:, :2] - LUG) ** 2).sum(1))]
    z = unit(np.array(FACING))
    under = [near(ring[at] + (0, -down, 0), 12) for down in (0.0, SIZE[1])]
    lean = (cloth[under[0]].mean(0) - cloth[under[1]].mean(0)) @ z / SIZE[1]
    z = unit(z + np.array((0.0, np.clip(lean, -0.35, 0.35), 0.0)))
    x = unit(np.cross((0.0, 1.0, 0.0), z))
    axes = np.array((x, np.cross(z, x), z))
    pivot = ring[at] + z * (SIZE[2] / 2 + OFF)
    # the strap: the line without the piece the camera takes, its two ends led into the lugs
    ring = np.roll(ring, -at, 0)
    step = np.linalg.norm(np.roll(ring, -1, 0) - ring, axis=1).mean()
    cut = int(np.ceil((RING[0] + 0.012) / step))
    line = ring[cut:len(ring) - cut + 1]
    lugs = [pivot + side * RING[0] * axes[0] + RING[1] * axes[1] for side in (-1, 1)]
    if np.linalg.norm(line[0] - lugs[0]) > np.linalg.norm(line[0] - lugs[1]):
        lugs.reverse()
    far = np.arange(len(line)) * step
    ends = [np.clip(1 - far / (1.6 * TAB), 0, 1) ** 2, np.clip(1 - far[::-1] / (1.6 * TAB), 0, 1) ** 2]
    line = line + ends[0][:, None] * (lugs[0] - line[0]) + ends[1][:, None] * (lugs[1] - line[-1])
    line = smooth(line, 2)
    # its way, the way out of the body (the mean normal of the cloth facing out of the ring), and across: one ribbon
    way = unit(np.gradient(line, axis=0))
    away = np.cross(way, np.cross(ahead, along))
    away *= np.sign((away * (line - line.mean(0))).sum(1))[:, None]
    out = []
    for p, a in zip(line, away):
        n = normals[near(p, 24)]
        n = n[n @ a > 0.3]
        out.append(n.mean(0) if len(n) else a)
    out = unit(smooth(np.array(out), 16))
    out = unit(out - (out * way).sum(1, keepdims=True) * way)
    side = np.cross(way, out)
    tab = np.maximum(np.clip(1 - far / TAB, 0, 1), np.clip(1 - far[::-1] / TAB, 0, 1))
    half = (WIDTH + (TAB_WIDTH - WIDTH) * np.clip(1.4 * tab, 0, 1))[:, None] / 2
    # off the cloth: over the highest of all its layers under the ribbon (the blouse's hem lies on the skirt)
    faces = cooked["positions"][tri]
    dots = np.concatenate((cloth, faces.mean(1), (faces + np.roll(faces, 1, 1)).reshape(-1, 3) / 2))
    lack = np.zeros(len(line))
    for k, p in enumerate(line):
        d = dots[((dots - p) ** 2).sum(1) < 0.04 ** 2] - p
        height = d @ out[k]
        under_it = (np.abs(d @ side[k]) < WIDTH / 2 + 0.004) & (np.abs(d @ way[k]) < 0.012) & (height < 0.03)
        if under_it.any():
            lack[k] = max(0.0, height[under_it].max() + CLEAR)
    lack = np.array([lack[max(k - 2, 0):k + 3].max() for k in range(len(lack))])[:, None]
    line = line + smooth(lack * (1 - np.clip(2 * tab - 0.6, 0, 1))[:, None], 3) * out
    # the joints: those of the nearest cloth, averaged over the neighbours along the strap; the ends the camera's
    w = kept[used[[near(p, 1)[0] for p in line]]]
    w = np.column_stack((smooth(w / np.maximum(w.sum(1, keepdims=True), 1e-6), 6), np.zeros(len(line))))
    held = np.clip(1.5 * tab, 0, 1)[:, None]
    w *= 1 - held
    w[:, -1:] += held
    m, bound = Mesh(), []

    def ribbon(first, last, wide, thick, face, edge):
        a0, b0 = line - wide * side, line + wide * side
        a1, b1 = a0 + thick * out, b0 + thick * out
        for k in range(first, last):
            n = k + 1
            for q, colour, normal in (((a1, b1), face(k), out), ((a0, a1), edge, -side), ((b0, b1), edge, side)):
                m.quad([q[0][k], q[0][n], q[1][n], q[1][k]], colour, [normal[k], normal[n], normal[n], normal[k]])
                bound.extend((k, n, n, k))
        for k, turn in ((first, -1), (last, 1)):
            m.quad([a0[k], b0[k], b1[k], a1[k]], edge, [turn * way[k]] * 4)
            bound.extend((k,) * 4)
    leather = np.nonzero(tab > 0.15)[0]
    ribbon(0, len(line) - 1, half, THICK, lambda k: "edge" if k in leather or k + 1 in leather else "strap", "edge")
    front = np.nonzero(line[:, 2] > origin[2])[0]
    slide = front[np.argmin(np.abs(line[front][:, 1] - (SHOULDER[1] - BUCKLE)))]
    ribbon(slide, slide + 1, half + 0.003, THICK + 0.003, lambda k: "metal", "metal")
    return m, w[bound], (pivot, axes)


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
    spine = names.index("spine")
    band, w, (pivot, turn) = strap(cooked, images)
    rest = cook.bind_globals(cooked["joints"])
    world = np.eye(4)
    world[:3, :3] = turn
    world[3, :3] = pivot
    parent = np.eye(4)
    parent[:, :3] = rest[spine][:, :3]
    local = world @ np.linalg.inv(parent)
    joint = len(names)
    cooked["joints"].append({"parent": spine, "name": "camera", "local": local[:, :3],
                             "inverse": np.linalg.inv(world)[:, :3]})
    foot = np.eye(4)
    foot[3, :3] = FOOT
    cooked["joints"].append({"parent": joint, "name": "cameraFoot", "local": foot[:, :3],
                             "inverse": np.linalg.inv(foot @ world)[:, :3]})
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
    cooked["materials"].append({"name": "Camera", "image": len(images) - 2, "factor": [1.0, 1.0, 1.0, 1.0], "alpha": cook.OPAQUE,
                                "cutoff": 0.5, "double": False, "shading": cook.CHARACTER, "toon": toon, "body": False})
    # the thighs hold it out of the legs; the spring is soft: it swings late, and its weight takes it back
    thighs = [k for k, c in enumerate(cooked["colliders"]) if cooked["joints"][c["joint"]]["name"] == "rightUpperLeg"]
    cooked["springs"].append({"name": "Camera", "centre": spine, "colliders": thighs, "joints": [
        {"joint": joint, "tail": [0.0, -float(SIZE[1]), 0.0], "hit_radius": 0.03, "stiffness": 0.7,
         "gravity_power": 0.35, "gravity_dir": [0.0, -1.0, 0.0], "drag": 0.35}]})
