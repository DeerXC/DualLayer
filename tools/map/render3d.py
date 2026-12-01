"""render3d.py - a small software renderer for studies of the look of a building (docs/DESIGN.md 6.12): triangles, a z-buffer, a shadow map from the sun or the
moon, flat colour in three steps of light, paint made from noise (plaster, stone, tile, cobbles, wood), and an ink line from the depth and the normals of the
picture (the same rules as the game's line pass: an outline where a pixel stands out from its neighbours, an inner edge where a surface turns). Nothing here is the
game: it is for judging a shape and a colour before they are built, and it runs without a GPU. Needs NumPy and Pillow.

A Scene collects triangles with a material and a world ('both', 'A' or 'B'); render(scene, world, camera) draws one world.
Axes: x right, y up, z forward (a left-handed world, as the game has it). Units: metres."""
import math

import numpy as np
from PIL import Image


# ------------------------------------------------------------------------------------------------------------------------------------- geometry
def norm(v):
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-12)


def _in_tri(p, a, b, c, eps=1e-12):
    d1 = (p[0] - b[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (p[1] - b[1])
    d2 = (p[0] - c[0]) * (b[1] - c[1]) - (b[0] - c[0]) * (p[1] - c[1])
    d3 = (p[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (p[1] - a[1])
    neg = d1 < -eps or d2 < -eps or d3 < -eps
    pos = d1 > eps or d2 > eps or d3 > eps
    return not (neg and pos)


def earclip(pts):
    """Triangles (index triples) of a simple polygon given as (x, y) points in any order of winding."""
    n = len(pts)
    idx = list(range(n))
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    if area < 0:
        idx.reverse()
    out = []
    guard = 0
    while len(idx) > 3 and guard < 5000:
        guard += 1
        m = len(idx)
        found = False
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12:
                continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if pts[j] in (a, b, c):
                    continue
                if _in_tri(pts[j], a, b, c):
                    ok = False
                    break
            if ok:
                out.append((i0, i1, i2))
                idx.pop(k)
                found = True
                break
        if not found:
            idx.pop(0)
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


class Scene:
    def __init__(self):
        self.tris = []
        self.mats = []
        self.worlds = []

    # ---- primitives
    def tri(self, a, b, c, mat, world="both"):
        self.tris.append(np.array([a, b, c], float))
        self.mats.append(mat)
        self.worlds.append(world)

    def quad(self, a, b, c, d, mat, world="both"):
        self.tri(a, b, c, mat, world)
        self.tri(a, c, d, mat, world)

    def retag(self, mark, world):
        """Gives `world` to what was built since `mark` and has no world of its own yet (its world is still "both")."""
        for i in range(mark, len(self.tris)):
            if self.worlds[i] == "both":
                self.worlds[i] = world

    def mark(self):
        return len(self.tris)

    def rot(self, mark, origin, axis, deg):
        """Turns what was added since `mark` about the line through `origin` along `axis`."""
        k = norm(axis)
        th = math.radians(deg)
        c, s = math.cos(th), math.sin(th)
        o = np.asarray(origin, float)
        for i in range(mark, len(self.tris)):
            P = self.tris[i] - o
            self.tris[i] = o + P * c + np.cross(k, P) * s + np.outer(P @ k, k) * (1 - c)

    def shift(self, mark, d):
        for i in range(mark, len(self.tris)):
            self.tris[i] = self.tris[i] + np.asarray(d, float)

    # ---- solids
    def box(self, x0, x1, y0, y1, z0, z1, mat, world="both", skip=()):
        P = lambda x, y, z: (x, y, z)
        f = {
            "front": (P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0)),
            "back": (P(x1, y0, z1), P(x0, y0, z1), P(x0, y1, z1), P(x1, y1, z1)),
            "left": (P(x0, y0, z1), P(x0, y0, z0), P(x0, y1, z0), P(x0, y1, z1)),
            "right": (P(x1, y0, z0), P(x1, y0, z1), P(x1, y1, z1), P(x1, y1, z0)),
            "bottom": (P(x0, y0, z1), P(x1, y0, z1), P(x1, y0, z0), P(x0, y0, z0)),
            "top": (P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)),
        }
        for name, q in f.items():
            if name not in skip:
                self.quad(*q, mat, world)

    def extrude(self, poly, origin, U, V, W, w0, w1, mat, world="both", caps=True):
        """A prism: the polygon `poly` ((u, v) points) in the plane spanned by U and V at depth w0, carried to depth w1 along W."""
        o = np.asarray(origin, float)
        U, V, W = (np.asarray(a, float) for a in (U, V, W))
        pt = lambda p, w: o + p[0] * U + p[1] * V + w * W
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            self.quad(pt(poly[i], w0), pt(poly[j], w0), pt(poly[j], w1), pt(poly[i], w1), mat, world)
        if caps:
            for a, b, c in earclip([tuple(p) for p in poly]):
                self.tri(pt(poly[a], w0), pt(poly[b], w0), pt(poly[c], w0), mat, world)
                self.tri(pt(poly[a], w1), pt(poly[b], w1), pt(poly[c], w1), mat, world)

    def prism_x(self, profile_zy, x0, x1, mat, world="both"):
        """A profile in (z, y) carried along x."""
        self.extrude(profile_zy, (0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0), x0, x1, mat, world)

    def prism_z(self, profile_xy, z0, z1, mat, world="both"):
        self.extrude(profile_xy, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), z0, z1, mat, world)

    def cyl(self, cx, cz, r, y0, y1, n, mat, world="both", r1=None):
        r1 = r if r1 is None else r1
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p0 = (cx + r * math.cos(a0), y0, cz + r * math.sin(a0))
            p1 = (cx + r * math.cos(a1), y0, cz + r * math.sin(a1))
            q0 = (cx + r1 * math.cos(a0), y1, cz + r1 * math.sin(a0))
            q1 = (cx + r1 * math.cos(a1), y1, cz + r1 * math.sin(a1))
            self.quad(p0, p1, q1, q0, mat, world)
            if r1 > 1e-6:
                self.tri((cx, y1, cz), q1, q0, mat, world)

    def flat(self, poly, origin, U, V, mat, world="both"):
        """A flat polygon (u, v points) in the plane through `origin` spanned by U and V."""
        o = np.asarray(origin, float)
        U, V = np.asarray(U, float), np.asarray(V, float)
        for a, b, c in earclip([tuple(p) for p in poly]):
            self.tri(o + poly[a][0] * U + poly[a][1] * V, o + poly[b][0] * U + poly[b][1] * V, o + poly[c][0] * U + poly[c][1] * V, mat, world)


# ------------------------------------------------------------------------------------------------------------------------------------- camera
class Cam:
    def __init__(self, eye, target, fov=60.0, W=1400, H=800, ortho=None):
        self.eye = np.asarray(eye, float)
        self.f = norm(np.asarray(target, float) - self.eye)
        up = np.array([0.0, 1.0, 0.0]) if abs(self.f[1]) < 0.99 else np.array([0.0, 0.0, 1.0])
        self.r = norm(np.cross(up, self.f))
        self.u = np.cross(self.f, self.r)
        self.W, self.H = W, H
        self.tan = math.tan(math.radians(fov) / 2.0)
        self.aspect = W / H
        self.ortho = ortho            # (half width, half height) in metres, or None for a perspective camera

    def project(self, P):
        rel = P - self.eye
        xc, yc, zc = rel @ self.r, rel @ self.u, rel @ self.f
        if self.ortho is None:
            return self.W / 2 + xc / np.maximum(zc, 1e-9) / (self.tan * self.aspect) * self.W / 2, self.H / 2 - yc / np.maximum(zc, 1e-9) / self.tan * self.H / 2, zc
        return self.W / 2 + xc / self.ortho[0] * self.W / 2, self.H / 2 - yc / self.ortho[1] * self.H / 2, zc

    def rays(self, ix, iy):
        """The vector with a forward part of 1 through the pixels (ix, iy) (perspective), or the shift of the pixels (ortho)."""
        sx = (ix + 0.5 - self.W / 2) / (self.W / 2)
        sy = -(iy + 0.5 - self.H / 2) / (self.H / 2)
        if self.ortho is None:
            return self.f[None, :] + (sx * self.tan * self.aspect)[:, None] * self.r[None, :] + (sy * self.tan)[:, None] * self.u[None, :]
        return (sx * self.ortho[0])[:, None] * self.r[None, :] + (sy * self.ortho[1])[:, None] * self.u[None, :]

    def world(self, ix, iy, z):
        d = self.rays(ix, iy)
        if self.ortho is None:
            return self.eye[None, :] + d * z[:, None]
        return self.eye[None, :] + d + self.f[None, :] * z[:, None]


def raster(tris, cam, near=0.1):
    """Depth (view z) and the index of the triangle at each pixel."""
    W, H = cam.W, cam.H
    depth = np.full((H, W), np.inf, np.float32)
    tid = np.full((H, W), -1, np.int32)
    N = len(tris)
    if N == 0:
        return depth, tid
    T = np.asarray(tris, float)
    sx, sy, zc = cam.project(T.reshape(-1, 3))
    sx, sy, zc = sx.reshape(N, 3), sy.reshape(N, 3), zc.reshape(N, 3)
    persp = cam.ortho is None
    items = []
    for i in range(N):
        z = zc[i]
        if persp and (z < near).any():
            if (z < near).all():
                continue
            # clip to z >= near in view space: interpolate in view space and reproject
            rel = T[i] - cam.eye
            vs = [(float(rel[k] @ cam.r), float(rel[k] @ cam.u), float(z[k])) for k in range(3)]
            out = []
            for k in range(3):
                a, b = vs[k], vs[(k + 1) % 3]
                ina, inb = a[2] >= near, b[2] >= near
                if ina:
                    out.append(a)
                if ina != inb:
                    t = (near - a[2]) / (b[2] - a[2])
                    out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, near))
            if len(out) < 3:
                continue
            pr = [(W / 2 + p[0] / p[2] / (cam.tan * cam.aspect) * W / 2, H / 2 - p[1] / p[2] / cam.tan * H / 2, p[2]) for p in out]
            for k in range(1, len(pr) - 1):
                items.append((i, pr[0], pr[k], pr[k + 1]))
        else:
            items.append((i, (sx[i][0], sy[i][0], z[0]), (sx[i][1], sy[i][1], z[1]), (sx[i][2], sy[i][2], z[2])))
    for i, (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) in items:
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        minx = max(int(math.floor(min(x0, x1, x2))), 0)
        maxx = min(int(math.ceil(max(x0, x1, x2))), W - 1)
        miny = max(int(math.floor(min(y0, y1, y2))), 0)
        maxy = min(int(math.ceil(max(y0, y1, y2))), H - 1)
        if minx > maxx or miny > maxy:
            continue
        X, Y = np.meshgrid(np.arange(minx, maxx + 1, dtype=np.float32) + 0.5, np.arange(miny, maxy + 1, dtype=np.float32) + 0.5)
        l0 = ((x1 - X) * (y2 - Y) - (x2 - X) * (y1 - Y)) / area
        l1 = ((x2 - X) * (y0 - Y) - (x0 - X) * (y2 - Y)) / area
        l2 = 1.0 - l0 - l1
        inside = (l0 >= -1e-5) & (l1 >= -1e-5) & (l2 >= -1e-5)
        if not inside.any():
            continue
        if persp:
            z = 1.0 / (l0 / z0 + l1 / z1 + l2 / z2)
        else:
            z = l0 * z0 + l1 * z1 + l2 * z2
        sub = depth[miny:maxy + 1, minx:maxx + 1]
        m = inside & (z < sub)
        if m.any():
            sub[m] = z[m]
            tid[miny:maxy + 1, minx:maxx + 1][m] = i
    return depth, tid


# ------------------------------------------------------------------------------------------------------------------------------------- noise
def _hash3(ix, iy, iz):
    h = np.sin(ix * 127.1 + iy * 311.7 + iz * 74.7) * 43758.5453
    return h - np.floor(h)


def vnoise(P, freq):
    """Value noise in 0 .. 1 at the points P (n, 3)."""
    q = P * freq
    i = np.floor(q)
    f = q - i
    f = f * f * (3 - 2 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _hash3(ix + dx, iy + dy, iz + dz)
    return out


def posterise(v, steps):
    return np.floor(v * steps) / steps


# ------------------------------------------------------------------------------------------------------------------------------------- the look
class Look:
    """The light and the colours of one moment."""

    def __init__(self, world):
        self.world = world
        if world == "A":
            self.L = norm((-0.62, 0.40, -0.67))          # toward the sun: low, from the left, over the water
            self.sun = np.array([0.74, 0.60, 0.40])
            self.amb = np.array([0.37, 0.32, 0.47])
            self.sky_top = np.array([0.50, 0.58, 0.78])
            self.sky_low = np.array([0.99, 0.77, 0.62])
            self.ink = np.array([0.17, 0.10, 0.12])
            self.fog = np.array([0.93, 0.74, 0.66])
        else:
            self.L = norm((0.40, 0.74, -0.54))           # toward the moon: high, from the right
            self.sun = np.array([0.30, 0.38, 0.55])
            self.amb = np.array([0.27, 0.31, 0.43])
            self.sky_top = np.array([0.10, 0.13, 0.23])
            self.sky_low = np.array([0.40, 0.45, 0.56])
            self.ink = np.array([0.06, 0.07, 0.14])
            self.fog = np.array([0.36, 0.41, 0.52])

    def albedo(self, c):
        c = np.asarray(c, float)
        if self.world == "A":
            return c
        g = float(c @ np.array([0.2126, 0.7152, 0.0722]))
        c = g + (c - g) * 0.36                           # the stone of B is a grey that has lost its colour
        return np.clip(c * np.array([0.92, 0.97, 1.06]) * 0.92, 0, 1)


KEEP_COLOUR = set()      # materials whose colour is the same in A and in B (a light: the lantern's circle is the one warm thing of the present; puzzle_view.py fills it)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def texture(kind, P, look):
    """A value factor (n,) and a tint (n, 3) that a material adds to its colour at the points P with normals N: paint, not geometry."""
    n = len(P)
    val = np.ones(n)
    tint = np.ones((n, 3))
    if kind == "plaster":
        v = vnoise(P, 0.9)
        v2 = vnoise(P + 17.0, 3.4)
        val = 1.0 + posterise(v - 0.5, 8) * 0.20 + posterise(v2 - 0.5, 6) * 0.07
        # a few darker streaks under ledges: vertical drips
        drip = vnoise(np.stack([P[:, 0] * 2.6 + P[:, 2] * 2.6, P[:, 1] * 0.22, np.zeros(n)], axis=1), 1.0)
        val *= 1.0 - 0.10 * (drip > 0.8)
    elif kind == "stone":
        course = 0.30
        row = np.floor(P[:, 1] / course)
        across = P[:, 0] + P[:, 2]
        joint = np.abs(((across + 0.42 * (row % 2)) % 0.62) - 0.31)
        seam = (np.abs(((P[:, 1] / course) % 1.0) - 0.5) > 0.465) | (joint > 0.292)
        val = 1.0 + (vnoise(P, 3.0) - 0.5) * 0.18
        val = np.where(seam, val * 0.80, val)
    elif kind == "tile":
        s = (P[:, 1] * 0.92 + P[:, 2] * 0.40) / 0.20
        row = np.floor(s)
        col = np.floor((P[:, 0] + 0.13 * (row % 2)) / 0.26)
        h = _hash3(row, col, np.zeros(n))
        val = 0.88 + h * 0.20
        val = np.where(np.abs((s % 1.0) - 0.5) > 0.44, val * 0.70, val)
        tint = np.stack([1.0 + (h - 0.5) * 0.10, 1.0 - (h - 0.5) * 0.04, 1.0 - (h - 0.5) * 0.10], axis=1)
    elif kind == "cobble":
        cx = P[:, 0] / 0.55
        cz = P[:, 2] / 0.42
        row = np.floor(cz)
        col = np.floor(cx + 0.5 * (row % 2))
        h = _hash3(col, row, np.zeros(n))
        fx = (cx + 0.5 * (row % 2)) % 1.0
        fz = cz % 1.0
        seam = (fx < 0.07) | (fz < 0.09)
        val = 0.86 + h * 0.20
        val = np.where(seam, val * 0.62, val)
    elif kind == "wood":
        b = (P[:, 0] + P[:, 2]) / 0.16
        h = _hash3(np.floor(b), np.zeros(n), np.zeros(n))
        val = 0.86 + h * 0.2
        val = np.where(np.abs((b % 1.0) - 0.5) > 0.46, val * 0.65, val)
    elif kind == "leaf":
        val = 0.85 + vnoise(P, 6.0) * 0.30
    if look.world == "B" and kind in ("plaster", "stone"):
        y = P[:, 1]
        tide = 5.9
        under = y < tide
        n2 = vnoise(P, 2.2)
        # under the line of the sea: dark and damp, green at the foot; a band of salt on the line
        val = np.where(under, val * (0.80 + 0.10 * n2), val)
        green = under & (y < 1.5 + n2 * 0.8)
        tint = np.where(green[:, None], tint * np.array([0.84, 1.00, 0.88]), tint)
        salt = np.abs(y - (tide + 0.05 + (n2 - 0.5) * 0.18)) < 0.07
        val = np.where(salt, val * 1.45, val)
        tint = np.where(salt[:, None], np.array([[1.0, 1.0, 1.06]]), tint)
    return val, tint


# ------------------------------------------------------------------------------------------------------------------------------------- render
def render(scene, world, cam, palette, kinds, emissive=(), ss=2, shadow_res=3072, ink_scale=1.0, sky_fn=None, shadow_box=None, fog=0.012, ink_fade=None):
    """Draws one world of the scene. palette: material -> (r, g, b) of A; kinds: material -> kind of paint ('plaster', 'stone', 'tile', ...); emissive: materials that
    give their own light (a lit window). ss: the picture is drawn ss times larger in each direction and averaged down. shadow_box: (low, high) corners of the part of the
    scene that casts and receives shadow (a small box gives a sharper map; outside it everything is lit). fog: how fast the air takes a far surface toward the fog colour (1 / metres; a view of a whole town
    wants a fifth of the default). Returns an RGB image (H, W, 3) of floats at the size of the camera."""
    look = Look(world)
    sel = [i for i, w in enumerate(scene.worlds) if w in ("both", world)]
    tris = [scene.tris[i] for i in sel]
    mats = [scene.mats[i] for i in sel]
    W, H = cam.W * ss, cam.H * ss
    big = Cam(cam.eye, cam.eye + cam.f, 60.0, W, H)
    big.f, big.r, big.u, big.tan, big.aspect, big.ortho = cam.f, cam.r, cam.u, cam.tan, cam.aspect, cam.ortho
    depth, tid = raster(tris, big)

    # ---- the light: an orthographic map of the whole scene along the direction of the light
    if shadow_box is not None:
        lo, hi = np.asarray(shadow_box[0], float), np.asarray(shadow_box[1], float)
        shadow_tris = [T_ for T_ in tris if (T_.mean(0) >= lo).all() and (T_.mean(0) <= hi).all()]
        centre = 0.5 * (lo + hi)
        radius = 0.5 * float(np.linalg.norm(hi - lo))
    else:
        shadow_tris = tris
        allp = np.concatenate(tris).reshape(-1, 3)
        centre = 0.5 * (allp.min(0) + allp.max(0))
        radius = 0.5 * float(np.linalg.norm(allp.max(0) - allp.min(0)))
    lcam = Cam(centre + look.L * (radius + 5.0), centre, 60.0, shadow_res, shadow_res, ortho=(radius, radius))
    ldepth, _ = raster(shadow_tris, lcam, near=-1e9)

    T = np.asarray(tris)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    mat_names = sorted(set(mats))
    mat_idx = {m: k for k, m in enumerate(mat_names)}
    tri_mat = np.array([mat_idx[m] for m in mats], np.int32)

    img = np.zeros((H, W, 3), np.float32)
    hit = tid >= 0
    # the sky
    yy = (np.arange(H)[:, None] + 0.5) / H
    sky = look.sky_top[None, None, :] * (1 - yy[..., None]) ** 1.2 + look.sky_low[None, None, :] * (1 - (1 - yy[..., None]) ** 1.2)
    img[:] = np.broadcast_to(sky, (H, W, 3))
    if sky_fn is not None:
        img = sky_fn(img, look, W, H)

    iy, ix = np.nonzero(hit)
    t = tid[iy, ix]
    z = depth[iy, ix].astype(np.float64)
    P = big.world(ix, iy, z)
    N = nrm[t].copy()
    toward = (cam.eye[None, :] - P)
    flip = (N * toward).sum(1) < 0
    N[flip] *= -1
    ndl = np.maximum((N * look.L[None, :]).sum(1), 0.0)
    band = np.where(ndl < 0.12, 0.0, np.where(ndl < 0.46, 0.55, 1.0))
    # the shadow of the light
    rel = P - lcam.eye
    lx = rel @ lcam.r
    ly = rel @ lcam.u
    lz = rel @ lcam.f
    sxl = np.clip(((shadow_res / 2 + lx / lcam.ortho[0] * shadow_res / 2)).astype(int), 0, shadow_res - 1)
    syl = np.clip(((shadow_res / 2 - ly / lcam.ortho[1] * shadow_res / 2)).astype(int), 0, shadow_res - 1)
    ld = ldepth[syl, sxl]
    bias = 0.05 + 0.10 * (1 - np.clip(ndl, 0, 1))
    lit = (lz <= ld + bias).astype(np.float64)
    if shadow_box is not None:
        outside = ((P < np.asarray(shadow_box[0])[None, :] - 0.01) | (P > np.asarray(shadow_box[1])[None, :] + 0.01)).any(1)
        lit = np.where(outside, 1.0, lit)
    shade = band * lit

    col = np.zeros((len(t), 3))
    mt = tri_mat[t]
    for m in mat_names:
        k = mat_idx[m]
        sel_m = mt == k
        if not sel_m.any():
            continue
        alb = np.asarray(palette.get(m, (0.8, 0.8, 0.8)), float) if m in KEEP_COLOUR else look.albedo(palette.get(m, (0.8, 0.8, 0.8)))
        kind = kinds.get(m)
        val, tint = texture(kind, P[sel_m], look) if kind else (1.0, 1.0)
        base = alb[None, :] * np.reshape(val, (-1, 1)) * tint
        if m in emissive:
            col[sel_m] = np.clip(alb[None, :] * np.reshape(val, (-1, 1)) * 1.0, 0, 1)
        else:
            col[sel_m] = base * (look.amb[None, :] + look.sun[None, :] * shade[sel_m][:, None])
    # a little air: far surfaces go toward the fog colour
    fogk = 1 - np.exp(-np.maximum(z - 14.0, 0.0) * fog)
    col = col * (1 - fogk[:, None]) + look.fog[None, :] * fogk[:, None]
    img[iy, ix] = np.clip(col, 0, 1)

    # ---- the ink: outlines where a pixel stands out of its neighbours, inner edges where a surface turns, a light line where the material changes
    d = depth.copy()
    d[~hit] = 1e4
    nb = np.zeros((H, W, 3), np.float32)
    nb[iy, ix] = N
    mid = np.full((H, W), -1, np.int32)
    mid[iy, ix] = mt
    ink = np.zeros((H, W), np.float32)
    for (dy, dx) in ((0, 1), (1, 0)):
        a = d[: H - dy, : W - dx]
        b = d[dy:, dx:]
        far = np.maximum(a, b)
        near = np.minimum(a, b)
        silhouette = (far - near) > (0.022 * near + 0.05)
        na, nbb = nb[: H - dy, : W - dx], nb[dy:, dx:]
        cos = (na * nbb).sum(-1)
        crease = (cos < 0.80) & ~silhouette & (a < 1e3) & (b < 1e3) & (np.abs(a - b) < 0.012 * near + 0.02)
        e = (silhouette | crease).astype(np.float32)
        if ink_fade is not None:                                        # the ink gives out with distance, so that far hills are not scribbled over
            e = e * (1.0 - smooth(ink_fade[0], ink_fade[1], near)).astype(np.float32)
        ma, mb = mid[: H - dy, : W - dx], mid[dy:, dx:]
        mchange = ((ma != mb) & (ma >= 0) & (mb >= 0) & ~silhouette & ~crease).astype(np.float32) * 0.45
        if ink_fade is not None:
            mchange = mchange * (1.0 - smooth(ink_fade[0], ink_fade[1], near)).astype(np.float32)
        e = np.maximum(e, mchange)
        ink[: H - dy, : W - dx] = np.maximum(ink[: H - dy, : W - dx], e)
        ink[dy:, dx:] = np.maximum(ink[dy:, dx:], e)
    if ss >= 2 and ink_scale > 0:                                     # a line one sample wider to the right, a little fainter
        ink = np.maximum(ink, np.roll(ink, 1, 1) * 0.9)
    yv2, xv2 = np.mgrid[0:H, 0:W].astype(np.float32)
    hand = 0.5 + 0.5 * np.sin(xv2 * 0.043 / ss * 2 + np.sin(yv2 * 0.029 / ss * 2) * 2.6) * np.sin(yv2 * 0.037 / ss * 2 + 1.3)
    ink = np.clip(ink * ink_scale * (0.72 + 0.28 * hand), 0, 1)
    img = img * (1 - ink[..., None] * 0.92) + look.ink[None, None, :] * ink[..., None] * 0.92

    # down to the size of the camera, and a soft dark corner
    out = img.reshape(cam.H, ss, cam.W, ss, 3).mean(axis=(1, 3))
    yv, xv = np.mgrid[0:cam.H, 0:cam.W]
    r = np.sqrt(((xv - cam.W / 2) / (cam.W / 2)) ** 2 + ((yv - cam.H / 2) / (cam.H / 2)) ** 2)
    out = out * (1 - 0.14 * smooth(0.55, 1.45, r))[..., None]
    return np.clip(out, 0, 1)


def save(img, path):
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
