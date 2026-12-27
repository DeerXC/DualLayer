"""Stones as they are drawn: slabs with a worn nose, flags, blocks of a wall, copings, posts of timber. Each has its own form and tone, and each corner the share of the sky it sees
(DESIGN 7.13, Flights). The town file takes them as one piece of art on the ramp of shades, as the rock (town rock_art): nothing is baked, so a stair follows its way when the ground moves.
"""
import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon

from .. import land as L, terrain as T


class Heap:
    """Triangles with a normal at each corner, a family (land.STONES) and a tone each; `dim`: what a corner's shade is multiplied by, for an edge too fine for the rays."""

    def __init__(self):
        self.tris, self.normals, self.dims, self.family, self.tone = [], [], [], [], []

    def add(self, tris, normals, family, tone, dims=None):
        tris = np.asarray(tris, float).reshape(-1, 3, 3)
        n = len(tris)
        self.tris.append(tris)
        self.normals.append(np.broadcast_to(np.asarray(normals, float).reshape(-1, 3, 3) if np.size(normals) > 3 else np.asarray(normals, float), (n, 3, 3)))
        self.dims.append(np.ones((n, 3)) if dims is None else np.asarray(dims, float).reshape(-1, 3))
        self.family.append(np.full(n, list(L.STONES).index(family)))
        self.tone.append(np.broadcast_to(np.asarray(tone, float), n))

    def sheet(self, p, n, family, tone, dim=None):
        """A sheet of (rows, columns) points `p` with their normals `n`, seen from the side its normals look to."""
        p, n = np.asarray(p, float), np.asarray(n, float)
        d = np.ones(p.shape[:2]) if dim is None else np.broadcast_to(dim, p.shape[:2])
        a = np.s_[:-1, :-1], np.s_[:-1, 1:], np.s_[1:, 1:], np.s_[1:, :-1]
        tri = lambda v, w: np.concatenate([np.stack([v[a[i]].reshape(-1, w) for i in t], 1) for t in ((0, 1, 2), (0, 2, 3))])
        q, m, e = tri(p, 3), tri(n, 3), tri(d[..., None], 1)[..., 0]
        face = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        area = np.linalg.norm(face, axis=1)
        turned = (face * m.sum(axis=1)).sum(axis=1) < 0
        q[turned], m[turned], e[turned] = q[turned][:, ::-1], m[turned][:, ::-1], e[turned][:, ::-1]
        keep = area > 1e-8
        self.add(q[keep], m[keep], family, tone, e[keep])

    def face(self, corners, look, family, tone, dim=None):
        """A flat polygon of three or more corners, seen from the side `look` points to."""
        c = np.asarray(corners, float)
        n = np.zeros(3)
        for k in range(1, len(c) - 1):
            n += np.cross(c[k] - c[0], c[k + 1] - c[0])
        if np.linalg.norm(n) < 1e-9:
            return
        d = np.ones(len(c)) if dim is None else np.asarray(dim, float)
        if n @ np.asarray(look, float) < 0:
            c, n, d = c[::-1], -n, d[::-1]
        n = n / np.linalg.norm(n)
        self.add([(c[0], c[k], c[k + 1]) for k in range(1, len(c) - 1)], n, family, tone, [(d[0], d[k], d[k + 1]) for k in range(1, len(c) - 1)])

    def blocks(self, quads, out, relief, bevel, family, tones, rough=0.0, rng=None):
        """Stones of a wall: `quads` (n, 4, 3) their outlines on the wall's plane, `out` (n, 3) the way they look; the middle of each stands `relief` out behind a chamfer of `bevel`,
        leaning by up to `rough` along each of its sides."""
        q, out = np.asarray(quads, float).reshape(-1, 4, 3), np.asarray(out, float).reshape(-1, 3)
        if not len(q):
            return
        relief = np.broadcast_to(np.asarray(relief, float), len(q))
        side = [np.linalg.norm(np.roll(q, -1, 1) - q, axis=2)]
        u = (np.roll(q, -1, 1) - q) / np.maximum(side[0], 1e-9)[..., None]                    # each corner goes in along both its sides
        b = np.minimum(bevel, 0.3 * np.minimum(side[0], np.roll(side[0], 1, 1)))[..., None]
        inner = q + (u - np.roll(u, 1, 1)) * b + out[:, None] * relief[:, None, None]
        if rough:
            a, b = rng.uniform(-rough, rough, (2, len(q), 1))                                 # each leans as a whole: a corner of its own would break the face into two tones
            inner = inner + out[:, None] * np.stack([a + b, b - a, -a - b, a - b], 1)
        faces = [inner] + [np.stack([q[:, k], q[:, (k + 1) % 4], inner[:, (k + 1) % 4], inner[:, k]], 1) for k in range(4)]
        for k, f in enumerate(faces):
            t = np.stack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]], 1).reshape(-1, 3, 3)
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            size = np.linalg.norm(n, axis=1)
            keep = size > 1e-8
            n = n / np.maximum(size, 1e-12)[:, None]
            flip = (n * np.repeat(out, 2, 0)).sum(1) < 0
            t[flip], n[flip] = t[flip][:, ::-1], -n[flip]
            if k == 0:                                                                          # lit as the wall: where the sun grazes it, a lean of two degrees made one stone light and the next blue
                n = np.repeat(out, 2, 0)
            self.add(t[keep], np.repeat(n[keep], 3, 0).reshape(-1, 3, 3), family, np.repeat(np.broadcast_to(tones, len(q)), 2)[keep])

    def box(self, frame, size, family, tone, chamfer=0.0, covered=()):
        """A box of `size` (x, y, z) in the frame (origin, three unit axes), its edges cut by `chamfer`. `covered`: the ends along z (-1 the foot, 1 the top) that another stone lies on, not drawn."""
        o, ax, h = np.asarray(frame[0], float), np.asarray(frame[1], float), np.asarray(size, float) / 2
        c = min(chamfer, 0.45 * float(h.min()))
        at = lambda *v: o + ax.T @ np.asarray(v, float)
        for k in range(3):                                                                     # the six faces, the twelve edges and the eight corners
            i, j = (k + 1) % 3, (k + 2) % 3
            for s in (-1, 1):
                def put(a, b, full):
                    v = np.zeros(3)
                    v[k], v[i], v[j] = s * h[k], a * (h[i] - c), b * (h[j] - c)
                    if full:                                                                   # the end of the edge toward i on its other face
                        v[k], v[i] = s * (h[k] - c), a * h[i]
                    return at(*v)
                if k < 2 or s not in covered:
                    self.face([put(a, b, False) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], ax[k] * s, family, tone)
                if c > 0.0:
                    for a in (-1, 1):
                        self.face([put(a, -1, False), put(a, 1, False), put(a, 1, True), put(a, -1, True)], ax[k] * s + ax[i] * a, family, tone)
        if c > 0.0:
            for s in np.ndindex(2, 2, 2):
                g = np.array(s) * 2 - 1
                self.face([at(*(g * (h - c * (np.arange(3) != k)))) for k in range(3)], ax.T @ g, family, tone)

    def arrays(self):
        if not self.tris:
            return np.zeros((0, 3, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3)), np.zeros(0, int), np.zeros(0)
        return tuple(np.concatenate(x) for x in (self.tris, self.normals, self.dims, self.family, self.tone))


def along_row(length, long, rng, before=None, least=0.0):
    """Cuts 0 .. length into stones about `long` = (least, most) m; the cuts keep off those of the row `before`, so no joint goes through two rows."""
    n = max(1, int(round(length / np.mean(long))))
    best, far = None, -1.0
    for _ in range(12):
        w = rng.uniform(*long, n)
        c = np.r_[0.0, np.cumsum(w)] * length / w.sum()
        gap = np.abs(c[1:-1, None] - before[None, 1:-1]).min() if before is not None and n > 1 and len(before) > 2 else 1.0
        if gap > far:
            best, far = c, gap
        if gap > max(least, 0.12):
            break
    return best


# ---------------------------------------------------------------------------------------------------- the shade of the corners
class Relief:
    """Heights over a box of the plan on a fine lattice: the ground and what stands on it. The rays of `seen` go over it."""

    def __init__(self, t, bounds, step):
        x0, y0, x1, y1 = bounds
        self.step, self.x0, self.y0 = step, x0, y0
        nx, ny = int((x1 - x0) / step) + 2, int((y1 - y0) / step) + 2
        self.x, self.y = np.meshgrid(x0 + np.arange(nx) * step, y0 + np.arange(ny) * step)
        self.z = np.asarray(T.surface(t['Hc'], self.x.ravel(), self.y.ravel()), float).reshape(self.x.shape)
        self.z = np.maximum(self.z, t['rock'].height(self.x, self.y))

    def window(self, outline):
        x0, y0, x1, y1 = outline.bounds
        i0, i1 = (int(np.clip((v - self.x0) / self.step + e, 0, self.x.shape[1])) for v, e in ((x0, 0), (x1, 2)))
        j0, j1 = (int(np.clip((v - self.y0) / self.step + e, 0, self.x.shape[0])) for v, e in ((y0, 0), (y1, 2)))
        return np.s_[j0:j1, i0:i1]

    def put(self, outline, height, over=True):
        """The height (a number or a function of x, y) inside `outline`; `over`: at least that, else exactly that."""
        w = self.window(outline)
        inside = contains_xy(outline, self.x[w], self.y[w])
        if inside.any():
            z = height(self.x[w], self.y[w]) if callable(height) else np.full(inside.shape, float(height))
            self.z[w] = np.where(inside, np.maximum(self.z[w], z) if over else z, self.z[w])

    def at(self, x, y):
        i = np.clip(np.rint((x - self.x0) / self.step).astype(np.int32), 0, self.x.shape[1] - 1)
        j = np.clip(np.rint((y - self.y0) / self.step).astype(np.int32), 0, self.x.shape[0] - 1)
        return self.z[j, i]


def seen(relief, p, n):
    """How much of the light of the sky the points p (m, 3) with normals n get, 0 .. 1: rays spread over the half space of the normal, more of them near it, each marched over the
    relief (land.STONE_SHADE). A ray that is stopped loses the more the nearer that is; one that goes down loses `down` of it, for lit stone stands there."""
    S = L.STONE_SHADE
    k = np.arange(S['rays']) + 0.5
    r, a = np.sqrt(k / S['rays']), k * np.pi * (3.0 - np.sqrt(5.0))                    # a sunflower: even over the disc, so weighed by the cosine over the half space
    local = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1.0 - r * r)], 1)
    key = np.round(n, 2)
    up = np.where(np.abs(key[:, 2:3]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
    u = np.cross(up, n)
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
    v = np.cross(n, u)
    lost = np.zeros(len(p))
    o = p + n * S['off']
    far = S['steps'][-1] * 1.25
    for ray in local:
        d = u * ray[0] + v * ray[1] + n * ray[2]
        open_ = np.ones(len(p), bool)
        weight = np.where(d[:, 2] < 0.0, S['down'], 1.0)
        for s in S['steps']:
            q = o + d * s
            hit = open_ & (relief.at(q[:, 0], q[:, 1]) > q[:, 2])
            lost += np.where(hit, weight * (1.0 - s / far), 0.0)
            open_ &= ~hit
    return 1.0 - lost / S['rays'] * S['strength']


def corner_shade(relief, tris, normals, dims):
    """The shade of each corner of a heap; a corner that several triangles share is asked once."""
    key = np.concatenate([tris.reshape(-1, 3), normals.reshape(-1, 3)], 1)
    uniq, back = np.unique(np.round(key, 3), axis=0, return_inverse=True)
    return np.clip(seen(relief, uniq[:, :3], uniq[:, 3:])[back.reshape(-1)].reshape(-1, 3) * dims, 0.0, 1.0)


def footprint(*corners):
    return Polygon([tuple(c[:2]) for c in corners]).convex_hull
