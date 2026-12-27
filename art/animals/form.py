"""form.py - one skin over the masses of an animal (docs/DESIGN.md 6.5).

An animal is blocked out as a sculptor does it: masses first (chest, haunch, skull), each an oval that is drawn along a line. Each mass is a field:
the distance to its surface, less than 0 inside. Two fields are joined by a minimum that is rounded where they are near each other (`join`), and that is
the skin over a haunch and a belly. The surface where the field is 0 is cut out as triangles (marching cubes), and the triangles that say little are
taken away (`fewer`, quadric error metrics). The normals are the slope of the field, so few triangles still shade as the smooth form.
Colours are fields too: the fine skin is cut along their line of 0 before the triangles are
taken away, and a white chest has a clean edge without a texture.
UNITS: metres; x to the animal's left as the game has it (+x), y up, +z where it looks.
"""
import heapq

import numpy as np
from skimage import measure

STEP = 0.0045           # UNITS: metres between two samples of the field


def line_of(rings, fine=6):
    """rings: rows of x y z and half the width and half the height; the same line in `fine` times as many, rounded through them (Catmull-Rom)."""
    r = np.asarray(rings, float)
    if len(r) < 3:
        return r
    p = np.vstack([2 * r[0] - r[1], r, 2 * r[-1] - r[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.arange(fine) / fine:
            a, b, c, d = p[i - 1:i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(r[-1])
    out = np.array(out)
    out[:, 3:] = np.maximum(out[:, 3:], 0.3 * r[:, 3:].min(axis=0))
    return out


def oval(q, radii):
    """About the distance of the points q to an ellipsoid round 0; exact on its surface."""
    k0 = np.linalg.norm(q / radii, axis=-1)
    k1 = np.linalg.norm(q / (radii * radii), axis=-1)
    return np.where(k0 < 1e-6, -np.min(radii, axis=-1), k0 * (k0 - 1.0) / np.maximum(k1, 1e-9))


def tube(rings, across=(1.0, 0.0, 0.0), fine=6):
    """The field of an oval drawn along a line. `across`: about the way its width goes."""
    line = line_of(rings, fine)

    def field(p):
        best = np.full(len(p), 1e9)
        for a, b in zip(line, line[1:]):
            along = b[:3] - a[:3]
            size = np.linalg.norm(along)
            if size < 1e-7:
                continue
            z = along / size
            x = np.asarray(across) - z * np.dot(across, z)
            x /= np.linalg.norm(x)
            y = np.cross(z, x)
            t = np.clip((p - a[:3]) @ z / size, 0.0, 1.0)
            w = a[3] + (b[3] - a[3]) * t
            h = a[4] + (b[4] - a[4]) * t
            q = p - (a[:3] + t[:, None] * along)
            radii = np.stack([w, h, np.minimum(w, h)], axis=1)
            best = np.minimum(best, oval(np.stack([q @ x, q @ y, q @ z], axis=1), radii))
        return best
    lo, hi = line[:, :3].min(axis=0), line[:, :3].max(axis=0)
    field.box = (lo - line[:, 3:].max(), hi + line[:, 3:].max())
    return field


def ball(at, radii, pitch=0.0, yaw=0.0, roll=0.0):
    """The field of one oval. The turns in degrees: pitch over x (its front goes down), yaw over y (its front goes to +x), roll over z (+x goes up)."""
    a, b, c = np.radians([pitch, yaw, roll])
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    turn = ry @ rx @ rz
    at, radii = np.asarray(at, float), np.asarray(radii, float)

    def field(p):
        return oval((p - at) @ turn, radii)
    field.box = (at - radii.max(), at + radii.max())
    return field


def bar(at, along, out, width, reach):
    """A stripe across a back, as a field to paint with: a band `width` metres wide square to `along`, that thins out to `reach` degrees from `out`."""
    at, z, y = np.asarray(at, float), np.asarray(along, float), np.asarray(out, float)
    z = z / np.linalg.norm(z)
    y = y - z * np.dot(y, z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)

    def field(p):
        q = p - at
        angle = np.abs(np.arctan2(q @ x, q @ y)) / np.radians(reach)
        return np.maximum(np.abs(q @ z + 0.010 * angle * angle) - 0.5 * width * np.sqrt(np.clip(1.0 - angle, 0.0, 1.0)), 0.02 * (angle - 1.0))
    return field


def any_of(*fields):
    return lambda p: np.min([f(p) for f in fields], axis=0)


def join(a, b, soft):
    """The nearer of two distances, rounded over `soft` metres where they are alike (a polynomial smooth minimum)."""
    h = np.maximum(soft - np.abs(a - b), 0.0) / max(soft, 1e-9)
    return np.minimum(a, b) - h * h * h * soft / 6.0


def cut(a, b, soft):
    """`a` without `b`."""
    return -join(-a, b, soft)


class Skin:
    """Masses under one skin. Each row of `masses`: the joint that moves it, its field, how softly it joins those before it (metres), and True when it
    is taken away in place of put on."""

    def __init__(self, masses, step=STEP):
        self.masses, self.step = masses, step

    def field(self, p):
        d = None
        for _, f, soft, away in self.masses:
            v = f(p)
            d = v if d is None else cut(d, v, soft) if away else join(d, v, soft)
        return d

    def normal(self, p, e=0.0015):
        n = np.stack([self.field(p + e * np.eye(3)[k]) - self.field(p - e * np.eye(3)[k]) for k in range(3)], axis=1)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def mesh(self, triangles, colours=(), within=None):
        """The points, their normals, the triangles and the colour of each (`paint`); of the box `within` alone, from corner to corner."""
        lo = np.min([f.box[0] for _, f, _, away in self.masses if not away], axis=0) - 3 * self.step
        hi = np.max([f.box[1] for _, f, _, away in self.masses if not away], axis=0) + 3 * self.step
        if within is not None:
            lo, hi = np.maximum(lo, within[0]), np.minimum(hi, within[1])
        axes = [np.arange(a, b, self.step) for a, b in zip(lo, hi)]
        grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
        volume = np.concatenate([self.field(part) for part in np.array_split(grid, max(1, len(grid) // 200000))]).reshape([len(a) for a in axes])
        v, f, _, _ = measure.marching_cubes(volume, 0.0, spacing=[self.step] * 3)
        v += lo
        for _ in range(3):  # onto the surface itself: the cubes cut it straight
            v -= self.field(v)[:, None] * self.normal(v)
        v, f, tone = paint(v, f, colours)
        v, f, tone = fewer(v, f, triangles, tone)
        v -= self.field(v)[:, None] * self.normal(v)
        n = self.normal(v)
        e = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        if np.einsum("ij,ij->i", e, n[f[:, 0]]).sum() < 0:  # the front is where the cross of two edges points out (left-handed, clockwise)
            f = f[:, [0, 2, 1]]
        return v, n, f, tone

    def hold(self, p, joints, blend=0.012):
        """How much each joint moves each point: the nearer its own masses, the more, evenly mixed over about `blend` metres."""
        near = np.full((len(p), len(joints)), 1e9)
        for joint, f, _, away in self.masses:
            if not away:
                k = joints.index(joint)
                near[:, k] = np.minimum(near[:, k], f(p))
        near -= near.min(axis=1, keepdims=True)
        w = np.exp(-near / (blend / 3.0))
        w[w < 0.02] = 0.0
        return w / w.sum(axis=1, keepdims=True)


def fewer(v, f, triangles, tone=None):
    """Takes edges away, the least missed first, until `triangles` are left. What an edge is worth is the sum of the squared distances of its new point to
    the planes of all triangles that met there (Garland and Heckbert, 1997). An edge between two colours of `tone`, or at the rim of a sheet, adds a plane that
    stands on it, so a line of the coat is dear to move and stays where it was painted."""
    v, f = v.copy(), [list(t) for t in f]
    quadric = np.zeros((len(v), 4, 4))
    faces = [set() for _ in v]
    for i, (a, b, c) in enumerate(f):
        n = np.cross(v[b] - v[a], v[c] - v[a])
        area = np.linalg.norm(n)
        if area > 1e-14:
            plane = np.append(n / area, -np.dot(n / area, v[a]))
            for k in (a, b, c):
                quadric[k] += area * np.outer(plane, plane)
        for k in (a, b, c):
            faces[k].add(i)
    tone = np.zeros(len(f), int) if tone is None else tone
    sides = {}
    for i, t in enumerate(f):
        for k in range(3):
            sides.setdefault(tuple(sorted((t[k], t[(k + 1) % 3]))), []).append(i)
    for (a, b), of in sides.items():
        if len(of) == 1 or tone[of[0]] != tone[of[1]]:
            t = f[of[0]]
            n = np.cross(np.cross(v[t[1]] - v[t[0]], v[t[2]] - v[t[0]]), v[b] - v[a])
            size = np.linalg.norm(n)
            if size > 1e-14:
                plane = np.append(n / size, -np.dot(n / size, v[a]))
                for k in (a, b):
                    quadric[k] += 4.0 * np.dot(v[b] - v[a], v[b] - v[a]) * np.outer(plane, plane)
    alive, stamp = [True] * len(f), [0] * len(v)
    count = len(f)
    heap = []

    def price(a, b):
        q = quadric[a] + quadric[b]
        middle = 0.5 * (v[a] + v[b])
        size = float(np.dot(v[a] - v[b], v[a] - v[b]))
        m = q[:3, :3] + 1e-3 * np.trace(q[:3, :3]) * np.eye(3)  # held near the middle where the skin is flat
        try:
            x = np.linalg.solve(m, 1e-3 * np.trace(q[:3, :3]) * middle - q[:3, 3])
        except np.linalg.LinAlgError:
            x = middle
        if np.dot(x - middle, x - middle) > size:
            x = middle
        h = np.append(x, 1.0)
        return float(h @ q @ h) + 1e-9 * size, x

    def offer(a, b):
        cost, x = price(a, b)
        heapq.heappush(heap, (cost, a, b, stamp[a], stamp[b], tuple(x)))

    for a, b in sides:
        offer(a, b)
    while count > triangles and heap:
        _, a, b, sa, sb, x = heapq.heappop(heap)
        if stamp[a] != sa or stamp[b] != sb:
            continue
        x = np.array(x)
        shared = faces[a] & faces[b]
        ring = [{k for i in faces[q] for k in f[i]} - {a, b} for q in (a, b)]
        if len(shared) != 2 or len(ring[0] & ring[1]) != 2:  # a hole would come, or two sheets would touch
            continue
        turned = False
        for i in (faces[a] | faces[b]) - shared:
            old = [v[k] for k in f[i]]
            new = [x if k in (a, b) else v[k] for k in f[i]]
            n0, n1 = np.cross(old[1] - old[0], old[2] - old[0]), np.cross(new[1] - new[0], new[2] - new[0])
            if np.dot(n0, n1) < 0.3 * np.linalg.norm(n0) * np.linalg.norm(n1):
                turned = True
                break
        if turned:
            continue
        v[a] = x
        quadric[a] += quadric[b]
        for i in shared:
            alive[i] = False
            for k in f[i]:
                faces[k].discard(i)
        for i in faces[b]:
            f[i][f[i].index(b)] = a
            faces[a].add(i)
        faces[b] = set()
        stamp[a] += 1
        stamp[b] = -1
        count -= 2
        for k in {k for i in faces[a] for k in f[i]} - {a}:
            offer(a, k)
    keep = np.array([t for t, on in zip(f, alive) if on])
    used, back = np.unique(keep, return_inverse=True)
    return v[used], back.reshape(-1, 3), np.asarray(tone)[np.array(alive)]


def paint(v, f, fields):
    """Cuts the skin along the line where each field is 0. Returns the points, the triangles, the colour of each triangle (the last field that is less
    than 0 on it, -1: none)."""
    v = [np.asarray(p) for p in v]
    f = [tuple(int(k) for k in t) for t in f]
    colour = [-1] * len(f)
    for c, field in enumerate(fields):
        value = list(field(np.array(v)))
        made, out, tone = {}, [], []

        def between(a, b):
            key = (min(a, b), max(a, b))
            if key not in made:
                t = value[key[0]] / (value[key[0]] - value[key[1]])
                made[key] = len(v)
                v.append(v[key[0]] + t * (v[key[1]] - v[key[0]]))
                value.append(0.0)
            return made[key]
        value = [1e-9 if abs(x) < 1e-9 else x for x in value]
        for t, was in zip(f, colour):
            inside = [value[k] < 0 for k in t]
            if all(inside) or not any(inside):
                out.append(t)
                tone.append(c if inside[0] else was)
                continue
            i = [k for k in range(3) if inside[k] == (sum(inside) == 1)][0]  # the corner that is alone on its side
            a, b, d = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            ab, ad = between(a, b), between(a, d)
            out += [(a, ab, ad), (ab, b, d), (ab, d, ad)]
            tone += [c, was, was] if inside[i] else [was, c, c]
        f, colour = out, tone
    return np.array(v), np.array(f), np.array(colour)


def wing(rows, triangles, colours=(), chord=13):
    """A sheet of feathers. rows: from the shoulder to the tip, x, y, z of the front edge, z of the back edge, the thickness. Returns the upper and
    the lower side, each as Skin.mesh does."""
    r = np.array([np.interp(np.linspace(0, len(rows) - 1, 10 * len(rows)), np.arange(len(rows)), c) for c in np.asarray(rows, float).T]).T
    points, faces = [], []
    for side in (1.0, -1.0):
        base = len(points)
        for x, y, front, back, thick in r:
            for u in np.linspace(0.0, 1.0, chord):
                arch = np.sqrt(u) * (1.0 - u) * 2.6  # thickest behind the front edge, as an arm under feathers
                points.append((x, y + thick * (side * 0.5 + 0.5) * arch - 0.35 * thick * u, front + (back - front) * u))
        for i in range(len(r) - 1):
            for k in range(chord - 1):
                a, b, c, d = base + i * chord + k, base + (i + 1) * chord + k, base + (i + 1) * chord + k + 1, base + i * chord + k + 1
                faces += [(a, b, c), (a, c, d)] if side > 0 else [(a, c, b), (a, d, c)]
    v, f, sides = np.array(points), np.array(faces), []
    for part, up in ((f[:len(f) // 2], 1.0), (f[len(f) // 2:], -1.0)):
        used, back = np.unique(part, return_inverse=True)
        p, t, tone = paint(v[used], back.reshape(-1, 3), colours)
        p, t, tone = fewer(p, t, triangles // 2, tone)
        n = np.zeros_like(p)
        e = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        if e[:, 1].sum() * up < 0:
            t, e = t[:, [0, 2, 1]], -e
        for k in range(3):
            np.add.at(n, t[:, k], e)
        sides.append((p, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), t, tone))
    return sides
