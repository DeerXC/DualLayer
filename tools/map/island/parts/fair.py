"""The fair of the evening of A: stalls on the market square, bunting, small lights along the quay, the fair's timber steps at the church porch, crates.
"""
import math
import numpy as np

from .. import terrain as T, spec
from ..mesh import P
from .houses import drawn_box

yf = T.quay_face

FAIR_STRIPES = [(0.82, 0.22, 0.18), (0.95, 0.88, 0.70), (0.2, 0.42, 0.55), (0.92, 0.72, 0.22)]


def bunting(mesh, p0, p1, sag):
    """A line with flags between two points, sagging by `sag`."""
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    m_ = max(4, int(np.linalg.norm(p1 - p0) / 1.2))
    for i in range(m_):      # the line
        s0, s1 = i / m_, (i + 1) / m_
        a_ = p0 + (p1 - p0) * s0; b_ = p0 + (p1 - p0) * s1
        a_[2] -= sag * 4 * s0 * (1 - s0); b_[2] -= sag * 4 * s1 * (1 - s1)
        mid = (a_ + b_) / 2; d_ = b_ - a_
        with mesh.part('iron', False):
            mesh.box(tuple(mid), (float(np.linalg.norm(d_)) + 0.02, 0.05, 0.05), math.atan2(d_[1], d_[0]), (0.25, 0.2, 0.18), tilt=(-math.atan2(d_[2], np.hypot(d_[0], d_[1])), 0.0))
    n = int(np.linalg.norm(p1 - p0) / 0.7)
    u = (p1 - p0)[:2] / np.linalg.norm((p1 - p0)[:2])
    with mesh.part('cloth', False):
        for i in range(n):      # the flags
            s = (i + 0.5) / n
            p = p0 + (p1 - p0) * s
            z = p[2] - sag * 4 * s * (1 - s)
            mesh.tri((p[0] - u[0] * 0.25, p[1] - u[1] * 0.25, z), (p[0] + u[0] * 0.25, p[1] + u[1] * 0.25, z), (p[0], p[1], z - 0.55), FAIR_STRIPES[i % 4], 0, 0.7)


def fair_things(mesh, H):
    """A only: stalls, bunting, lights, crates, the fair's timber steps."""
    k = 0
    rng = np.random.default_rng(12)
    for x in np.arange(5.5, 25.5, 3.4):      # stalls on the market square
        for y in (-8.2, -5.0):
            if rng.random() < 0.3 or 11.5 < x < 18.5 or x > 24.0:      # (the foot of the stall stair is at x 27)
                continue
            z = spec.SQUARE_Z
            with mesh.part('wood'):
                mesh.box((x, y, z + 0.55), (2.2, 1.2, 1.1), 0, P['wood'])
            with mesh.part('cloth', False):
                for j in range(4):
                    mesh.quad((x - 1.1 + j * 0.55, y - 0.9, z + 2.3), (x - 1.1 + (j + 1) * 0.55, y - 0.9, z + 2.3), (x - 1.1 + (j + 1) * 0.55, y + 0.7, z + 2.8), (x - 1.1 + j * 0.55, y + 0.7, z + 2.8), FAIR_STRIPES[(j + k) % 4], 0, 0.7)
            for sx in (-1.0, 1.0):
                drawn_box(mesh, 'wood', (x + sx, y - 0.8, z + 1.2), (0.08, 0.08, 2.3), 0, P['wood'])
            k += 1
    zc = T.height_at(H, *spec.CHURCH_SQUARE) + 6.2      # bunting across the church square and the sea stair
    for (p0, p1, sag) in (((-40, 8.5, zc + 1.0), (-27, 0, zc), 0.8), ((-40, 0.5, zc + 0.5), (-27, 7, zc + 0.6), 0.7), ((-36, 12, zc + 0.6), (-30, -2, zc), 0.6),
                          ((12.4, -19.5, 9.5), (17.6, -19.5, 9.3), 0.5), ((12.4, -14, 9.8), (17.6, -14, 9.6), 0.5), ((3, -9.5, 12.0), (26, -9.5, 12.0), 1.4),
                          ((-14.6, -16, 12.5), (-9.4, -16, 12.5), 0.5)):
        bunting(mesh, p0, p1, sag)
    zz = T.height_at(H, *spec.CHURCH_SQUARE)      # the fair's timber steps at the church porch and the crates by the slipway
    with mesh.part('wood'):
        for s in range(14):
            mesh.box((-29.5 + s * 0.3, 9.5, zz + 0.2 + s * 0.2), (0.3, 1.4, 0.18), 0, P['wood'])
        for (x, y) in ((40.5, yf(40.5) + 1.2), (44, yf(44) + 1.6)):
            mesh.box((x, y, 1.6), (1.2, 1.2, 1.2), 0.3, (0.8, 0.7, 0.45))
    for x in np.arange(-19, 42, 3.1):      # fair lights: small warm bulbs along the quay, high on the facades
        mesh.box((x, yf(x) + 6.0, 5.2 + 0.25 * math.sin(x * 0.9)), (0.09, 0.09, 0.09), 0, (1.0, 0.85, 0.5), e=0.9)
