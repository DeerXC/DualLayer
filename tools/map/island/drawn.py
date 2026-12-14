"""What is drawn, asked by a ray: where a thing that hangs meets the face it hangs on (docs/DESIGN.md 7.10).

A prop on a wall was put on the outline of the plan's building. Where a piece of art draws that building, its wall stands a little behind the outline (the
outline is the collider's), and the prop hung 0.2 to 0.5 m in the air before it. `Faces` holds the triangles that are drawn (the generator's, and the art's of
the moment when the town is built) and answers where a ray first meets one.
"""
import numpy as np


class Faces:
    """Drawn triangles (n, 3, 3) on the island's axes."""

    def __init__(self, tri):
        self.tri = np.asarray(tri, float).reshape(-1, 3, 3)
        self.lo, self.hi = self.tri.min(axis=1), self.tri.max(axis=1)

    def first(self, origin, toward, reach):
        """How far along the unit direction `toward` from `origin` the first triangle is met, within `reach`; None when none is (Moller and Trumbore)."""
        o = np.asarray(origin, float); d = np.asarray(toward, float)
        end = o + d * reach
        near = ((self.hi >= np.minimum(o, end) - 1e-6) & (self.lo <= np.maximum(o, end) + 1e-6)).all(axis=1)
        a, b, c = self.tri[near, 0], self.tri[near, 1], self.tri[near, 2]
        if not len(a):
            return None
        e1, e2 = b - a, c - a
        s = np.cross(d, e2)
        det = e1 @ s if e1.ndim == 1 else np.einsum('ij,ij->i', e1, s)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        w = o - a
        u = np.einsum('ij,ij->i', w, s) * inv
        q = np.cross(w, e1)
        v = (q @ d) * inv
        t = np.einsum('ij,ij->i', e2, q) * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t >= 0) & (t <= reach)
        return float(t[hit].min()) if hit.any() else None

    def on_wall(self, x, y, z, normal, out, reach):
        """The point (x, y) of a mount at height z, moved along its outward `normal` onto the first drawn face behind or before it: the ray starts `out`
        metres in front of the place and goes `reach` metres in. None when it meets nothing."""
        n = np.array([normal[0], normal[1], 0.0])
        t = self.first(np.array([x, y, z]) + n * out, -n, out + reach)
        return None if t is None else (float(x + n[0] * (out - t)), float(y + n[1] * (out - t)))
