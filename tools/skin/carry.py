"""carry.py - what the traveller carries: the instant camera on her back on a strap across the body (docs/DESIGN.md 6.7),
added to the cooked character by cook.py --camera.

The strap. A strap lies on the cloth, and is stiff enough to pass over what is narrow. So its line is found in two steps, in
the plane that holds the line from the left shoulder to the right hip and the axis from back to front: the outermost
cloth in every direction round the middle (lie), then a line eased many times that is never let under it (draped). The number of
times is its stiffness: none, and it creases into every fold; endless, and it is a taut string that spans the hollows of the
back and the chest, which looks like a hoop round her.
Across, it is a flat ribbon of one width, square to its way and to the body's normal under it.
Every point of it is bound to the joints of the nearest cloth of the torso (the skirt's and the sleeve's own small joints
counted as the hip's and the shoulder's), averaged along the strap, so it bends with the back and slides nowhere.

The camera. A rigid body held by one new joint of the back between its two lugs, which is a spring of one bone
(VRMC_springBone, as the hair is): it swings a little late in the run and settles after a stop. It hangs in the strap: turned
toward the strap's slope, its rings drawn out the way the strap pulls, its back flat on the blouse and pressed a little into it.
It is worn slid round to the small of the back, as one does to run: clear of the arm's swing, of the thigh and of the skirt.

The colours are tiles of one small picture, so the whole prop is one material and one draw; a tile has the weave of the
webbing, the seam of the pad or the grain of the leather in it.
"""
import io

import numpy as np
from PIL import Image

WIDTH = 0.030                       # metres: the strap
THICK = 0.0026
GOES = (0.000, 0.17)                # metres of the strap from the camera's edge that go with it: whole, none
BALL = 0.30                         # metres: the ball that stands for her back (hang.py: a small one lets it slide off)
CLEAR = 0.0024                      # metres between the cloth and the strap
SKIRT_CLEAR = 0.004                 # and round the hip, where the skirt's cloth moves under it
SHOULDER = (-0.088, 1.36)           # x, y of the line it lies along, seen from the front: the left shoulder
HIP = (0.135, 1.060)                # and the right side of the waist, on the band: a raised thigh lifts what is under it
TURNS = 720                         # directions round the body in which the cloth is looked for
STIFF = 140                        # times the line is eased: how far the strap spans a hollow
STEP = 0.006                        # metres between two places along the strap
LUG = np.array((0.045, 1.180))      # x, y on the strap's line the camera hangs at: the small of the back, with room for both ends
ROLL = 44.0                         # degrees the camera is turned toward the strap's slope
SINK = 0.002                        # metres the camera's back is pressed into the cloth
SIZE = np.array((0.104, 0.074, 0.030))   # metres: the camera's body, across, up, deep
RING = np.array((0.0670, -0.012, -0.006))    # x, y, z of the outer bar of its two rings from the joint between them
LEAD = 0.075                        # metres of the strap from a ring to where it is on its line
CLIP = (0.012, 0.042)               # metres from the ring: the clip that holds the strap
GIVE = (0.055, 0.10)                # metres past the clip over which the strap goes from the camera's way of moving to the
                                    # body's: above, it ends below the collar, which would come through; below, it takes the hip
TAB_WIDTH = 0.018                   # metres: the strap in the ring
PAD = (0.085, 0.040, 0.0046)        # metres: half the length of the pad on the shoulder, its width, its thickness
BUCKLE = 0.13                       # metres down the chest from the shoulder: the slide the length is set by
TAIL = 0.085                        # metres of loose strap below the slide

#           base               shade (sRGB, 0 .. 255)
COLOURS = {"strap": ((164, 76, 60), (116, 54, 60)), "edge": ((136, 54, 48), (94, 38, 48)),
           "pad": ((50, 60, 92), (30, 36, 64)), "clip": ((44, 46, 62), (26, 28, 44)),
           "shell": ((50, 62, 96), (30, 38, 68)), "face": ((228, 218, 200), (170, 160, 170)),
           "leather": ((132, 80, 58), (88, 52, 52)), "dark": ((38, 40, 54), (24, 26, 40)),
           "rubber": ((28, 30, 40), (18, 20, 32)), "glass": ((44, 70, 112), (22, 32, 62)),
           "glint": ((206, 222, 236), (120, 140, 170)), "metal": ((198, 164, 104), (128, 96, 80))}
OUTLINED = ("strap", "edge", "pad", "clip", "shell", "leather")
TILE = 128                          # pixels: a colour's square in the picture
THREAD = (222, 210, 190)            # the seams


def tile(name, colour):
    """A colour's square, (TILE, TILE, 3): what is woven, sewn or worn in it. Across it is u, along the strap v."""
    out = np.ones((TILE, TILE, 3)) * colour
    v, u = (np.mgrid[:TILE, :TILE] + 0.5) / TILE
    rim = np.abs(u - 0.5) * 2
    if name == "strap":                                             # ribs across, and a darker line down each side
        out *= (1 + 0.05 * np.cos(2 * np.pi * 4 * v) * np.cos(2 * np.pi * 12 * u))[..., None]
        out *= np.where(np.abs(rim - 0.52) < 0.07, 0.78, 1.0)[..., None]
    if name == "pad":                                               # a seam inside each edge
        out[(np.abs(rim - 0.80) < 0.035) & (v % 0.5 < 0.32)] = np.array(THREAD) * colour[2] / COLOURS[name][0][2]
        out *= np.where(rim > 0.93, 0.86, 1.0)[..., None]
    if name == "leather":                                           # worn: broad stains, a little grain
        dice = np.random.default_rng(7)
        for size, by in ((4, 0.16), (9, 0.12), (40, 0.05)):
            grid = Image.fromarray((dice.random((size, size)) * 255).astype(np.uint8)).resize((TILE, TILE), Image.BICUBIC)
            out *= (1 + by * (np.asarray(grid) / 127.5 - 1))[..., None]
        out[(np.abs(v - 0.90) < 0.012) & (u % 0.05 < 0.032)] = np.array(THREAD) * colour[2] / COLOURS[name][0][2]    # its seam
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def palette(row, colours=None):
    """The picture of the colours (row 0) or of their shades (row 1): a PNG, one square a colour."""
    data = io.BytesIO()
    squares = [tile(name, np.array(c[row], float)) for name, c in (colours or COLOURS).items()]
    Image.fromarray(np.concatenate(squares, 1)).save(data, "PNG")
    return data.getvalue()


def drawn():
    """The picture of what gets a dark outline: the large parts; the lens and the metal are too small for one."""
    return palette(0, {name: ((255 * (name in OUTLINED),) * 3,) * 2 for name in COLOURS})


def cell(name, u=0.5, v=0.5):
    """The uv in a colour's square; the outer pixels are left out, so that no neighbour's colour comes in."""
    return (list(COLOURS).index(name) + 0.06 + 0.88 * u) / len(COLOURS), 0.06 + 0.88 * v


class Mesh:
    """Triangles with their own corners' normals, clockwise seen from outside."""

    def __init__(self):
        self.p, self.n, self.uv, self.i = [], [], [], []

    def quad(self, corners, colour, normals=None, uv=((0.5, 0.5),) * 4):
        """Four corners in turn, `uv` in the colour's square; the winding is chosen so that the face looks along its normal."""
        c = np.asarray(corners, float)
        flat = np.cross(c[1] - c[0], c[2] - c[0])
        flat = flat / max(np.linalg.norm(flat), 1e-12)
        if normals is None:
            normals = [flat] * 4
        first = len(self.p)
        self.p += list(c)
        self.n += list(np.asarray(normals, float))
        self.uv += [cell(colour, *at) for at in uv]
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
            span = np.maximum(np.ptp(at[row, :, :2], 0), 1e-9)
            flat = (at[row, :, :2] - at[row, :, :2].min(0)) / span
            for k in range(1, n - 1, 2):
                js = (0, k, k + 1, (k + 2) % n)
                self.quad([c + at[row, j] for j in js], cap or colour, [(0, 0, side)] * 4, [flat[j] for j in js])

    def prism(self, centre, shape, deep, colour, edge, cap=None):
        """A box with cut corners, `shape` = (across, up, corner[, other corner[, eased]]) of cut() and `deep` along z, its front
        and back rims rounded by `edge`."""
        w, h, c, o, r = (*shape, *(shape[2], 0.0015)[len(shape) - 3:])

        def ring(inset):
            less = inset * (2 - np.sqrt(2))                         # what a corner's cut loses when all sides move in
            return cut(w - 2 * inset, h - 2 * inset, max(c - less, 0.0002), max(o - less, 0.0002), r)
        rings = [(-deep / 2 + edge * (1 - np.cos(a)), ring(edge * (1 - np.sin(a)))) for a in np.radians((0, 45, 90))]
        self.loft(centre, rings + [(-z, r) for z, r in reversed(rings)], colour, cap)

    def block(self, centre, size, colour, corner, edge, cap=None):
        """A rounded box: its four edges along z of radius `corner`, those round its front and back of radius `edge`."""
        self.prism(centre, (size[0], size[1], corner, corner, corner * 0.5), size[2], colour, min(edge, corner * 0.4), cap)

    def round(self, centre, steps, colour, cap=None):
        """A turned shape: [(radius, z), ...] from back to front."""
        turn = np.linspace(0, 2 * np.pi, 25)[:-1]
        circle = np.column_stack((np.cos(turn), np.sin(turn)))
        self.loft(centre, [(z, r * circle) for r, z in steps], colour, cap)


def cut(w, h, corner, other=None, round_=0.0015):
    """A box's outline with its corners cut off, `corner` at the lower two and `other` at the upper two; each of
    the eight new corners is eased by `round_`. Counter-clockwise, about the middle."""
    c, o = corner, corner if other is None else other
    x, y = w / 2, h / 2
    p = np.array([(x - c, -y), (x, -y + c), (x, y - o), (x - o, y), (-x + o, y), (-x, y - o), (-x, -y + c), (-x + c, -y)])
    before, after = unit(np.roll(p, 1, 0) - p), unit(np.roll(p, -1, 0) - p)
    length = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    r = np.minimum(round_, 0.45 * np.minimum(length, np.roll(length, 1)))[:, None]
    a, b = p + r * before, p + r * after
    return np.stack((a, (a + 2 * p + b) / 4, b), 1).reshape(-1, 2)


def camera():
    """The instant camera in its own axes: x across, y up, +z out of the lens, the joint (the origin) between its lugs."""
    m = Mesh()
    w, h, d = SIZE
    y, f = -h / 2 + 0.004, d / 2                                       # the body's middle, and its front
    low = y - h / 2
    m.prism((0, y, 0), (w, h, 0.009, 0.012, 0.0025), d, "shell", 0.0035)
    # the old half case: leather round the lower half, sewn along its top
    m.prism((0, low + 0.0165, 0), (w + 0.004, 0.035, 0.009, 0.0012, 0.0012), d + 0.004, "leather", 0.003)
    m.prism((0, low + 0.0110, f + 0.0030), (w * 0.80, 0.0125, 0.003), 0.008, "dark", 0.001)       # where a photo comes out
    m.block((0, low + 0.0105, f + 0.0070), (w * 0.70, 0.0036, 0.001), "rubber", 0.001, 0.0003)
    # the pale face, the plate and the lens off the middle
    m.prism((0, y + 0.0155, f + 0.0005), (w * 0.90, 0.0330, 0.005, 0.008), 0.005, "face", 0.0010)
    lens = np.array((0.0150, y + 0.0055, f))
    m.prism(lens + (0, 0, 0.0025), (0.0500, 0.0500, 0.0146), 0.009, "shell", 0.0012)
    m.round(lens, ((0.0222, 0.006), (0.0222, 0.0125), (0.0210, 0.0135)), "dark")
    m.round(lens, ((0.0205, 0.013), (0.0205, 0.0190), (0.0192, 0.0202)), "rubber")
    m.round(lens, ((0.0178, 0.0195), (0.0178, 0.0216), (0.0166, 0.0224)), "metal")
    m.round(lens, ((0.0146, 0.0220), (0.0140, 0.0230), (0.0085, 0.0242)), "glass")
    m.block(lens + (-0.0052, 0.0056, 0.0238), (0.0062, 0.0042, 0.001), "glint", 0.0015, 0.0003)
    m.block(lens + (0.0050, -0.0052, 0.0238), (0.0028, 0.0022, 0.001), "glint", 0.0008, 0.0003)
    m.prism((-0.0295, y + 0.0215, f + 0.0035), (0.0235, 0.0140, 0.003, 0.004), 0.005, "dark", 0.0008)  # the finder
    m.prism((-0.0295, y + 0.0215, f + 0.0060), (0.0175, 0.0090, 0.002, 0.003), 0.0015, "glass", 0.0004)
    m.block((-0.0265, y + 0.0232, f + 0.0069), (0.0090, 0.0016, 0.0006), "glint", 0.0005, 0.0002)
    m.round((-0.0360, y + 0.0062, f + 0.0030), ((0.0058, 0), (0.0058, 0.0030), (0.0046, 0.0042)), "strap")    # the shutter
    for k in range(3):
        m.block((-0.0200, y + 0.0092 - 0.0040 * k, f + 0.0032), (0.0085, 0.0016, 0.0010), "dark", 0.0005, 0.0002)
    m.block((0.0150, y + h / 2 + 0.0030, -0.002), (0.030, 0.0080, 0.018), "dark", 0.003, 0.001)      # the hot shoe
    m.block((-0.0320, y + h / 2 + 0.0015, -0.002), (0.015, 0.0050, 0.012), "metal", 0.0015, 0.0008)
    for side in (-1, 1):                                               # an eye, and the ring through it the strap ends in
        eye = w / 2 + 0.0030
        for up in (-0.0045, 0.0045):
            m.block((side * eye, RING[1] + up, RING[2]), (0.0090, 0.0034, 0.0080), "metal", 0.0010, 0.0004)
        m.block((side * (eye + 0.0032), RING[1], RING[2]), (0.0026, 0.0110, 0.0080), "metal", 0.0008, 0.0004)
        for x, up, across, high in ((RING[0], 0, 0.0026, 0.0246), (w / 2 + 0.0012, 0, 0.0026, 0.0246),
                                    ((RING[0] + w / 2 + 0.0012) / 2, 0.0107, RING[0] - w / 2 + 0.0014, 0.0026),
                                    ((RING[0] + w / 2 + 0.0012) / 2, -0.0107, RING[0] - w / 2 + 0.0014, 0.0026)):
            m.block((side * x, RING[1] + up, RING[2]), (across, high, 0.0026), "metal", 0.0009, 0.0004)
        m.block((side * RING[0], RING[1], RING[2]), (0.0085, TAB_WIDTH, 0.0066), "strap", 0.0015, 0.0006)       # the strap round the bar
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


def outermost(corners, origin, ways):
    """How far the triangles reach from `origin` (3) or (n, 3) along each of `ways` (n, 3): the last one met, nan for none."""
    a, e, g = corners[:, 0], corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    out = np.full(len(ways), np.nan)
    for k, (o, way) in enumerate(zip(np.broadcast_to(origin, ways.shape), ways)):
        p = np.cross(way, g)                                        # Moeller and Trumbore
        det = (e * p).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            s = o - a
            u = (s * p).sum(1) / det
            q = np.cross(s, e)
            v = (q @ way) / det
            t = (q * g).sum(1) / det
        hit = (np.abs(det) > 1e-14) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        if hit.any():
            out[k] = t[hit].max()
    return out


def filled(a):
    """A closed row with its gaps bridged from side to side."""
    known = np.nonzero(~np.isnan(a))[0]
    return np.interp(np.arange(len(a)), known, a[known], period=len(a))


def draped(cloth, times):
    """A closed line eased `times` over the row `cloth` of heights, never under it."""
    line = cloth.copy()
    for _ in range(times):
        line = np.maximum((np.roll(line, 1) + 2 * line + np.roll(line, -1)) / 4, cloth)
    return line


def lie(corners, origin, along, across):
    """The closed line of the strap round the body in the plane of `along` and the way ahead, (n, 3), even steps."""
    turn = 2 * np.pi * np.arange(TURNS) / TURNS
    ways = np.cos(turn)[:, None] * AHEAD + np.sin(turn)[:, None] * along
    under = np.max([filled(outermost(corners, origin + shift * across, ways)) for shift in np.linspace(-0.2, 0.2, 3) * WIDTH], 0)
    line = draped(under, STIFF)
    ring = origin + line[:, None] * ways
    hip = np.clip(1 - (ring[:, 1] - ring[:, 1].min()) / (0.22 * np.ptp(ring[:, 1])), 0, 1)
    ring = origin + (line + CLEAR + (SKIRT_CLEAR - CLEAR) * hip)[:, None] * ways
    closed = np.vstack((ring, ring[:1]))
    far = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))))
    at = np.linspace(0, far[-1], int(far[-1] / STEP), endpoint=False)
    return np.stack([np.interp(at, far, closed[:, c]) for c in range(3)], 1)


def smooth(a, passes):
    """Rows averaged with their neighbours along an open line, its ends kept in place."""
    for _ in range(passes):
        a = np.concatenate((a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]))
    return a


AHEAD = np.array((0.0, 0.0, 1.0))


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def hang(cloth, normals, at, across):
    """Where the camera hangs, its joint (3) and its axes as rows: at the place `at` of the strap, its back on the cloth
    there, turned toward the strap's slope by ROLL. The upper ring is in the strap's plane (`across` is its normal), so that the
    strap runs straight into it from the shoulder; the lower one is where the strap turns round the hip anyway."""
    near = ((cloth - at) ** 2).sum(1) < 0.055 ** 2
    near &= normals[:, 2] < -0.3
    z = unit(normals[near].mean(0))
    z = unit(z * (1.0, 0.0, 1.0) + (0.0, np.clip(z[1], -0.25, 0.25), 0.0))
    x = unit(np.cross((0.0, 1.0, 0.0), z))
    y = np.cross(z, x)
    c, s = np.cos(np.radians(ROLL)), np.sin(np.radians(ROLL))
    axes = np.array((c * x + s * y, c * y - s * x, z))
    place = (cloth - at) @ axes.T
    under = (np.abs(place[:, 0]) < SIZE[0] / 2) & (place[:, 1] < 0) & (place[:, 1] > -SIZE[1]) & (np.abs(place[:, 2]) < 0.06)
    joint = at + (place[under, 2].max() - SINK + SIZE[2] / 2) * z
    upper = RING @ axes
    flat = across - (across @ z) * z
    return joint - ((joint + upper - at) @ across) / (flat @ across) * flat, axes


def led(ring, goal, corners, middle):
    """The strap from the camera's ring `goal` to where it is on its line `ring` (n, 3; from the camera on): one curve, laid on
    the cloth as soon as it is off the ring."""
    start, way = ring[0], unit(ring[0] - ring[3])
    reach = np.linalg.norm(goal - start)
    t = np.linspace(0, 1, max(int(reach / STEP), 4) + 1)[:, None]
    pull = unit(goal - start)
    line = ((2 * t ** 3 - 3 * t ** 2 + 1) * start + (t ** 3 - 2 * t ** 2 + t) * reach * way +
            (3 * t ** 2 - 2 * t ** 3) * goal + (t ** 3 - t ** 2) * reach * pull)[::-1]
    axis = np.column_stack((np.full(len(line), middle[0]), line[:, 1], np.full(len(line), middle[2])))
    out = unit(line - axis)
    far = outermost(corners, axis, out)
    on = axis + (np.where(np.isnan(far), np.linalg.norm(line - axis, axis=1), far) + CLEAR + THICK / 2)[:, None] * out
    share = np.clip(np.arange(len(line)) * STEP / 0.030, 0, 1)[:, None]
    share = share * share * (3 - 2 * share)
    return np.concatenate((line + share * (on - line), ring[1:]))


def strap(cooked, images, slim=1.0, shoulder=SHOULDER, cushion=PAD):
    """The strap's mesh, its vertices' joints and weights (a column more than the figure has joints: the camera's), and
    the camera's place: its joint, its axes as rows, and the joint of the body it hangs on. `slim`: the share of its width and its
    pad's that is left; `shoulder` and `cushion`: other ones than SHOULDER and PAD."""
    broad = slim * WIDTH
    tri, kept, _ = torso(cooked, images)
    corners = cooked["positions"][tri].astype(float)
    top, low = np.array((*shoulder, 0.0)), np.array((*HIP, 0.0))
    middle, along = (top + low) / 2, unit(top - low)
    ring = lie(corners, middle, along, np.cross(AHEAD, along))
    used = np.unique(tri)
    cloth, normals = cooked["positions"][used].astype(float), unit(cooked["normals"][used].astype(float))

    def near(p, count):
        return np.argsort(((cloth - p) ** 2).sum(1))[:count]
    back = np.nonzero(ring[:, 2] < middle[2])[0]
    at = back[np.argmin(((ring[back][:, :2] - LUG) ** 2).sum(1))]
    dots = np.concatenate((cloth, corners.mean(1), (corners + np.roll(corners, 1, 1)).reshape(-1, 3) / 2))
    pivot, axes = hang(np.concatenate((cloth, corners.mean(1))),
                       np.concatenate((normals, unit(cooked["normals"][tri].astype(float).mean(1)))), ring[at],
                       np.cross(AHEAD, along))
    # the strap: its line without the piece the camera takes, each end led into the ring on its side
    ring = np.roll(ring, -at, 0)
    rings = [pivot + np.array((side, 1, 1)) * RING @ axes for side in (-1, 1)]
    if np.linalg.norm(ring[8] - rings[0]) > np.linalg.norm(ring[8] - rings[1]):
        rings.reverse()
    gone = [np.argmax(np.linalg.norm(r - goal, axis=1) * (np.arange(len(r)) * STEP > 0.05) > LEAD)
            for r, goal in ((ring, rings[0]), (ring[::-1], rings[1]))]
    first = led(ring[gone[0]:], rings[0], corners, middle)
    line = led(ring[:len(ring) - gone[1]][::-1][:len(ring) - gone[1] - gone[0]], rings[1], corners, middle)
    ahead_of = len(first) - (len(ring) - gone[0])                   # the places led in at the first end
    line = np.concatenate((first[:ahead_of + 1], line[::-1]))
    line = smooth(line, 12)
    far = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))))
    end = np.minimum(far, far[-1] - far)                            # metres from the nearer ring
    # its way, the way out of the body (the mean normal of the cloth facing out of the ring), and across: one ribbon
    way = unit(np.gradient(line, axis=0))
    away = np.cross(way, np.cross(AHEAD, along))
    away *= np.sign((away * (line - middle)).sum(1))[:, None]
    out = []
    for p, a in zip(line, away):
        n = normals[near(p, 40)]
        n = n[n @ a > 0.75]                                         # not the turned edge of a hem: the strap curled round it
        out.append(n.mean(0) if len(n) else a)
    out = unit(smooth(np.array(out), 30))
    turn = np.clip(1 - end / 0.03, 0, 1)[:, None]                   # in the ring it lies as the camera does
    out = unit(out * (1 - turn) + axes[2] * turn)
    out = unit(out - (out * way).sum(1, keepdims=True) * way)
    side = np.cross(way, out)
    ease = np.clip((end - CLIP[1]) / 0.02, 0, 1)
    half = (TAB_WIDTH + (broad - TAB_WIDTH) * ease * ease * (3 - 2 * ease)) / 2
    peak = int(np.argmax(line[:, 1]))
    over = np.clip(1 - np.abs(far - far[peak]) / cushion[0], 0, 1)      # 1 in the middle of the pad, 0 at its ends
    pad = np.nonzero(over > 0)[0]
    padded = slim * cushion[1] / 2 * np.minimum(1.0, 0.72 + 3 * over)
    # off the cloth: over the highest of its layers under the ribbon (the blouse's hem lies on the skirt)
    for _ in range(4):
        lack = np.zeros(len(line))
        for k, p in enumerate(line):
            d = dots[((dots - p) ** 2).sum(1) < 0.03 ** 2] - p
            height = d @ out[k]
            under = (np.abs(d @ side[k]) < half[k]) & (np.abs(d @ way[k]) < 0.006) & (height < 0.012)
            if under.any():
                lack[k] = max(0.0, height[under].max() + CLEAR)
        lack = np.array([lack[max(k - 3, 0):k + 4].max() for k in range(len(lack))])
        line = smooth(line + (smooth(lack, 6) * np.clip(end / 0.03, 0, 1))[:, None] * out, 3)
    # the joints: those of the nearest cloth, averaged over the neighbours along the strap; the ends the camera's
    w = kept[used[[near(p, 1)[0] for p in line]]]
    w = np.column_stack((smooth(w / np.maximum(w.sum(1, keepdims=True), 1e-6), 10), np.zeros(len(line))))
    upper = (far < far[-1] / 2) == (line[0, 1] > line[-1, 1])        # the half that ends in the upper ring
    held = np.clip(1 - (end - CLIP[1]) / np.where(upper, *GIVE), 0, 1)[:, None]
    held = held * held * (3 - 2 * held)
    w *= 1 - held
    w[:, -1:] += held
    m, bound = Mesh(), []

    def ribbon(first, last, wide, thick, face, edge, base=0.0):
        """The strap from place `first` to `last`, `wide` to each side, `base` off its line."""
        wide, base = np.broadcast_to(wide, len(line))[:, None], np.broadcast_to(base, len(line))[:, None]
        a0, b0 = line - wide * side + base * out, line + wide * side + base * out
        a1, b1 = a0 + thick * out + 0.0006 * side, b0 + thick * out - 0.0006 * side
        lift = 0.45 * side                                          # the rims catch the light as rounded ones do
        for k in range(first, last):
            n = k + 1
            t = (0.25 * (k % 4), 0.25 * (k % 4) + 0.25)
            for q, colour, normal, u in (((a1, b1), face, (unit(out - lift), unit(out + lift)), (0, 1)),
                                         ((a0, a1), edge, (-side, unit(out - side)), None),
                                         ((b0, b1), edge, (side, unit(out + side)), None)):
                uv = ((0.5, 0.5),) * 4 if u is None else ((0, t[0]), (0, t[1]), (1, t[1]), (1, t[0]))
                m.quad([q[0][k], q[0][n], q[1][n], q[1][k]], colour, [normal[0][k], normal[0][n], normal[1][n], normal[1][k]], uv)
                bound.extend((k, n, n, k))
        for k, turn in ((first, -1), (last, 1)):
            m.quad([a0[k], b0[k], b1[k], a1[k]], edge, [turn * way[k]] * 4)
            bound.extend((k,) * 4)

    def bars(k, wide, high, thick, colour, base, centre=False):
        """A frame of bars about place k, wide across the strap and high along it."""
        spots = [(0, high / 2, wide, thick), (0, -high / 2, wide, thick), (wide / 2, 0, thick, high + thick), (-wide / 2, 0, thick, high + thick)]
        for x, y, a, b in spots + ([(0, 0, wide, thick)] if centre else []):
            o = line[k] + x * side[k] + y * way[k] + base * out[k]
            axis = np.array((side[k] * a / 2, way[k] * b / 2, out[k] * thick / 2))
            for c in range(3):
                for sign in (-1, 1):
                    p, q, r = sign * axis[c], axis[(c + 1) % 3], axis[(c + 2) % 3]
                    m.quad([o + p - q - r, o + p + q - r, o + p + q + r, o + p - q + r], colour)
                    bound.extend((k,) * 4)

    def place(metres):
        return int(np.argmin(np.abs(far - metres)))
    ribbon(0, len(line) - 1, half, THICK, "strap", "edge")
    ribbon(pad[0], pad[-1], padded, cushion[2] + 0.0045, "pad", "pad", -0.0045)     # down to the cloth: no strap to be seen under it
    for start, stop in (CLIP, (far[-1] - CLIP[1], far[-1] - CLIP[0])):
        ribbon(place(start), place(stop), TAB_WIDTH / 2 + 0.0025, THICK + 0.0036, "clip", "clip", -0.0008)
        ribbon(place((start + stop) / 2 - 0.004), place((start + stop) / 2 + 0.004), 0.0035, 0.0010, "strap", "edge", THICK + 0.0028)
    front = np.nonzero(line[:, 2] > middle[2])[0]
    slide = front[np.argmin(np.abs(line[front][:, 1] - (shoulder[1] - BUCKLE)))]
    bars(slide, broad + 0.007, 0.020, 0.0032, "metal", THICK + 0.0020, True)
    # the loose end: down from the slide, off the strap a little more the further it is
    down = 1 if line[min(slide + 3, len(line) - 1), 1] < line[slide, 1] else -1
    ends = sorted((slide, slide + down * int(TAIL / STEP)))
    off = THICK + 0.0002 + 0.16 * (far - far[slide]) ** 2 / TAIL
    ribbon(*ends, broad / 2 - 0.0070 * slim, 0.0020, "strap", "edge", off)
    tip = ends[1] if down > 0 else ends[0]
    ribbon(*sorted((tip, tip - down)), broad / 2 - 0.0064 * slim, 0.0028, "edge", "edge", off - 0.0004)
    # the camera goes with the part of the body it lies on: held by another, it slid on the blouse and bent the strap above it
    bearer = int(kept[used[near(pivot, 40)]].sum(0).argmax())
    return m, w[bound], (pivot, axes, bearer)


def smooth_step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def quantized(w):
    """The four heaviest joints of each row as ids and bytes that sum to 255."""
    ids = np.argsort(-w, axis=1)[:, :4]
    top = np.take_along_axis(w, ids, 1)
    b = np.floor(255 * top / top.sum(1, keepdims=True)).astype(int)
    b[:, 0] += 255 - b.sum(1)
    ids[b == 0] = 0
    return ids.astype(np.uint8), b.astype(np.uint8)


def add(cooked, images, colours=None, slim=1.0, shoulder=SHOULDER, cushion=PAD, lever=0.0):
    """Adds the strap and the camera to the cooked character: a joint with its spring, a part, a material, two images. `colours`: other
    values than COLOURS for some of its names; `slim` and `shoulder` as in `strap`. `lever`: metres over its upper edge that the camera turns about, with the strap's end
    beside it: 0 and it turns in its rings alone; more, and the end of the strap goes with it (docs/DESIGN.md 6.7)."""
    unknown = set(colours or {}) - set(COLOURS)
    if unknown:
        raise ValueError("[camera]: no such colour: " + ", ".join(sorted(unknown)))
    colours = {**COLOURS, **(colours or {})}
    import cook
    names = [j["name"] for j in cooked["joints"]]
    band, w, (pivot, turn, bearer) = strap(cooked, images, slim, shoulder, cushion)
    rest = cook.bind_globals(cooked["joints"])
    world = np.eye(4)
    world[:3, :3] = turn
    world[3, :3] = pivot + lever * turn[1]
    parent = np.eye(4)
    parent[:, :3] = rest[bearer][:, :3]
    local = world @ np.linalg.inv(parent)
    joint = len(names)
    cooked["joints"].append({"parent": bearer, "name": "camera", "local": local[:, :3],
                             "inverse": np.linalg.inv(world)[:, :3]})
    body = camera()
    p = np.concatenate((np.array(band.p), np.array(body.p) @ turn + pivot))
    n = np.concatenate((np.array(band.n), np.array(body.n) @ turn))
    uv = np.concatenate((np.array(band.uv), np.array(body.uv)))
    i = np.concatenate((np.array(band.i), np.array(body.i) + len(band.p)))
    if lever > 0:
        goes = 1 - smooth_step(GOES[0], GOES[1], np.linalg.norm(np.array(band.p) - pivot, axis=1))[:, None]
        w = w / w.sum(1, keepdims=True) * (1 - goes)
        w[:, joint] += goes[:, 0]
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
    images += [(palette(0, colours), "png"), (palette(1, colours), "png"), (drawn(), "png")]
    toon = {**cooked["materials"][-1]["toon"], "mtoon": True, "shade_image": len(images) - 2, "shade": [1.0, 1.0, 1.0],
            "shift": -0.05, "toony": 0.95, "normal_image": -1, "normal_scale": 1.0, "emissive_image": -1,
            "emissive": [0.0, 0.0, 0.0], "matcap_image": -1, "matcap": [0.0, 0.0, 0.0], "outline_image": len(images) - 1,
            "mask_image": -1, "outline_width": 0.5 * cooked["materials"][-1]["toon"]["outline_width"]}    # its parts are small
    cooked["materials"].append({"name": "Camera", "image": len(images) - 3, "factor": [1.0, 1.0, 1.0, 1.0], "alpha": cook.OPAQUE,
                                "cutoff": 0.5, "double": False, "shading": cook.CHARACTER, "toon": toon, "body": False})
    # the thighs hold it out of the legs; the spring is firm: the strap holds it, and it swings a little late. Its centre is the
    # figure's root: seen from the back that bears it, the rise and fall of a run is no motion, and it was stuck to her
    tail = float(SIZE[1]) + lever
    thighs = [k for k, c in enumerate(cooked["colliders"]) if cooked["joints"][c["joint"]]["name"] == "rightUpperLeg"]
    if lever > 0:                                                       # and one large ball its back: out it may go, in 3 mm
        middle = world[3, :3] - tail * turn[1] - (BALL + 0.03 - 0.003) * turn[2]
        offset = (middle - rest[bearer][3, :3]) @ np.linalg.inv(rest[bearer][:3, :3])
        cooked["colliders"].append({"joint": bearer, "shape": cook.SPHERE, "offset": [float(x) for x in offset],
                                    "tail": [0.0, 0.0, 0.0], "radius": BALL})
        thighs.append(len(cooked["colliders"]) - 1)
    cooked["springs"].append({"name": "Camera", "centre": 0, "colliders": thighs, "joints": [
        {"joint": joint, "tail": [0.0, -tail, 0.0], "hit_radius": 0.03, "stiffness": 1.0 if lever > 0 else 1.6,
         "gravity_power": 0.15, "gravity_dir": [0.0, -1.0, 0.0], "drag": 0.2 if lever > 0 else 0.3}]})
