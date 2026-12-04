"""Solid pieces on the ground that the plan of map v5 asks for, in a frame that follows a building (or the quay): boxes and ramps given as (u, v) from its front.

A building's frame: u along its tangent (to the east on the quay), v along its normal from the front (the quay side) toward the back (the lane side), z up. Every piece is
solid (the body stands on its top and is stopped by its sides) unless it is made inside `mesh.part(role, False)`.
"""
import math

import numpy as np

from ..mesh import P


class Frame:
    """The frame of a building: its front-centre, its tangent and normal."""

    def __init__(self, b):
        self.t = np.array(b['t'], float)
        self.n = np.array([-self.t[1], self.t[0]])
        self.o = np.array(b['c'], float) - self.n * b['d'] / 2
        self.w, self.d = b['w'], b['d']
        self.ang = math.atan2(self.t[1], self.t[0])

    def pt(self, u, v):
        return self.o + self.t * u + self.n * v

    def box(self, mesh, u0, u1, v0, v1, z0, z1, col, topcol=None, k=0.8):
        """A box between two values of u and v and two heights."""
        c = self.pt(0.5 * (u0 + u1), 0.5 * (v0 + v1))
        mesh.box((c[0], c[1], 0.5 * (z0 + z1)), (u1 - u0, v1 - v0, z1 - z0), self.ang, col, topcol, 0.0, k)

    def ramp(self, mesh, u0, u1, v0, v1, z0, z1, base, col, topcol=None):
        """A ramp across u from u0 to u1, from v0 (top z0) to v1 (top z1), down to z = base."""
        a = self.pt(0.5 * (u0 + u1), v0); b = self.pt(0.5 * (u0 + u1), v1)
        mesh.wedge(a, b, u1 - u0, z0, z1, base, col, topcol)


def tone(col, f):
    return tuple(np.clip(np.array(col) * f, 0, 1))


def debris_box(mesh, c, size, ang, rng, col=None, tilt=True):
    """A broken block or timber thrown down: a box a little out of true."""
    col = col or tone(P['stone'], rng.uniform(0.7, 0.95))
    mesh.box(c, size, ang + rng.uniform(-0.3, 0.3), col, tilt=(rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25)) if tilt else None)
