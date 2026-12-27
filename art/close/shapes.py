"""shapes.py - the solids that the close things are made of (docs/DESIGN.md 6.14): turned, cut from a sheet, drawn along a line, laid.

Every edge is rounded as a real one is, and a normal is shared by the faces that meet at less than CREASE: a cup shades as round and keeps its rim.
UNITS: metres; x to the right of the reader, y away from them, z up, the origin at the middle of the thing's box."""
import numpy as np

CREASE = 47.0  # UNITS: degrees


def srgb(code):
    return tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


class Piece:
    """A thing of one or more colours: triangles with the normals of their corners."""

    def __init__(self):
        self.runs = {}

    def add(self, mesh, colour, crease=CREASE):
        V, F = (np.asarray(m) for m in mesh)
        F = F.astype(int)
        corners = V[F]
        face = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        size = np.linalg.norm(face, axis=1)
        F, corners, face, size = F[size > 1e-13], corners[size > 1e-13], face[size > 1e-13], size[size > 1e-13]
        unit = face / size[:, None]
        _, same = np.unique(np.round(corners.reshape(-1, 3), 6), axis=0, return_inverse=True)
        same = same.reshape(-1, 3)
        at = {}
        for i, row in enumerate(same):
            for k in row:
                at.setdefault(k, []).append(i)
        limit = np.cos(np.radians(crease))
        N = np.zeros_like(corners)
        for i, row in enumerate(same):
            for c, k in enumerate(row):
                near = np.array(at[k])
                near = near[unit[near] @ unit[i] > limit]
                n = face[near].sum(axis=0)
                N[i, c] = n / max(np.linalg.norm(n), 1e-12)
        self.runs.setdefault(colour, []).append((corners, N))
        return self

    def put(self, other, at=(0.0, 0.0, 0.0), yaw=0.0, tilt=0.0, roll=0.0, size=1.0):
        """Another piece in this one: tilted round its x, rolled round its y, turned round z (degrees), moved to `at`."""
        a, b, c = np.radians([tilt, roll, yaw])
        rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
        ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
        rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
        m = (rz @ ry @ rx).T
        for colour, parts in other.runs.items():
            for V, N in parts:
                self.runs.setdefault(colour, []).append((V @ m * size + np.asarray(at, float), N @ m))
        return self


def rings(rows, closed=True, caps=(False, False)):
    """A skin over rows of points, each a ring of the same count, from the first to the last; seen from outside a ring runs to the left (counter-clockwise from above)."""
    n = len(rows[0])
    V = np.vstack(rows)
    F = []
    for r in range(len(rows) - 1):
        for k in range(n if closed else n - 1):
            a, b, c, d = r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k
            F += [(a, b, c), (a, c, d)]
    for on, r, turn in ((caps[0], 0, -1), (caps[1], len(rows) - 1, 1)):
        if on:
            V = np.vstack([V, V[r * n:r * n + n].mean(axis=0)])
            for k in range(n):
                F.append((len(V) - 1, r * n + k, r * n + (k + 1) % n)[::turn])
    return V, np.array(F)


def turned(profile, n=36, at=(0.0, 0.0, 0.0)):
    """A profile of (radius, height), from the foot outside up and over, turned round z."""
    t = np.arange(n) * 2 * np.pi / n
    rows = [np.column_stack([r * np.cos(t), r * np.sin(t), np.full(n, z)]) + np.asarray(at) for r, z in ((max(r, 1e-4), z) for r, z in profile)]
    return rings(rows)


def round_rect(wide, deep, corner, n=6):
    """The outline of a rectangle with round corners, counter-clockwise."""
    out = []
    for k, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for a in np.linspace(-90 + 90 * k, 90 * k, n + 1):
            out.append((sx * (0.5 * wide - corner) + corner * np.cos(np.radians(a)), sy * (0.5 * deep - corner) + corner * np.sin(np.radians(a))))
    return np.array(out)


def slab(wide, deep, low, high, corner=0.004, edge=0.002, at=(0.0, 0.0), n=6, steps=3):
    """A plate with round corners and rounded edges from `low` to `high`."""
    edge = min(edge, 0.49 * (high - low))
    rows = []
    for z0, way in ((low + edge, -1), (high - edge, 1)):
        turns = np.linspace(0, 90, steps + 1)
        for t in np.radians(turns[::-1] if way < 0 else turns):
            inside = edge * (1 - np.cos(t))
            ring = round_rect(wide - 2 * inside, deep - 2 * inside, max(corner - inside, 1e-4), n)
            rows.append(np.column_stack([ring + at, np.full(len(ring), z0 + way * edge * np.sin(t))]))
    return rings(rows, caps=(True, True))


def rod(points, radius, n=10, caps=True):
    """A round line through `points`; `radius`: one for all or one a point."""
    p = np.asarray(points, float)
    r = np.broadcast_to(radius, len(p))
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way[0], (0, 0, 1) if abs(way[0][2]) < 0.9 else (1, 0, 0))
    rows = []
    for q, w, d in zip(p, r, way):
        side = side - d * (side @ d)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        t = np.arange(n) * 2 * np.pi / n
        rows.append(q + w * (np.outer(np.cos(t), up) + np.outer(np.sin(t), side)))
    return rings(rows, caps=(caps, caps))


def sheet(wide, deep, on, nx=14, ny=18, corner=0.0, thick=0.0007):
    """A sheet of paper over the surface `on(x, y)` -> z, both its sides and its edge."""
    x, y = np.linspace(-0.5 * wide, 0.5 * wide, nx + 1), np.linspace(-0.5 * deep, 0.5 * deep, ny + 1)
    top = np.array([(a, b, on(a, b)) for b in y for a in x])
    F = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            F += [(a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)]
    n = len(top)
    V = np.vstack([top, top - (0, 0, thick)])
    F += [(b + n, a + n, c + n) for a, b, c in list(F)]
    rim = [j for j in range(nx + 1)] + [(j + 1) * (nx + 1) - 1 for j in range(1, ny + 1)] + [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(ny - 1, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        F += [(a + n, b + n, b), (a + n, b, a)]
    return V, np.array(F)
