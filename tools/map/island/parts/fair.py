"""The fair of the evening of A: stalls on the market square, bunting, small lights along the quay, the fair's timber steps at the church porch, crates.

What hangs is held (docs/DESIGN.md 7.10): each end of a line of bunting is a hook on the wall that is drawn behind it, else a fair pole stood on the floor
under it; each bulb of the quay hangs on an arm from the facade behind it. Until 2026-12-14 the lines were pairs of end points written here as numbers, on the
generator's walls of that day: after the art replaced the houses most ended in the air, and the 23 m line over the square always had.
"""
import contextlib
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


def square_stalls():
    """The places (x, y) of the fair's stalls on the market square: on a grid, a few left out, none on the hall's axis nor by the foot of the stall stair (x 27)."""
    rng = np.random.default_rng(12)
    out = []
    for x in np.arange(5.5, 25.5, 3.4):
        for y in (-8.2, -5.0):
            if rng.random() < 0.3 or 11.5 < x < 18.5 or x > 24.0:
                continue
            out.append((float(x), y))
    return out


def fair_things(mesh, H, art_stalls=False):
    """A only: stalls and crates (what hangs is `hung`, made once the faces it hangs on are). `art_stalls`: the stalls of the square are drawn by art (spec.ART pieces
    'stalls'): their solid counters stay, as the collider."""
    k = 0
    for x, y in square_stalls():                                  # stalls on the market square
        with (mesh.collider() if art_stalls else contextlib.nullcontext()):
            z = spec.SQUARE_Z
            with mesh.part('wood'):
                mesh.box((x, y, z + 0.55), (2.2, 1.2, 1.1), 0, P['wood'])
            with mesh.part('cloth', False):
                for j in range(4):
                    mesh.quad((x - 1.1 + j * 0.55, y - 0.9, z + 2.3), (x - 1.1 + (j + 1) * 0.55, y - 0.9, z + 2.3), (x - 1.1 + (j + 1) * 0.55, y + 0.7, z + 2.8), (x - 1.1 + j * 0.55, y + 0.7, z + 2.8), FAIR_STRIPES[(j + k) % 4], 0, 0.7)
            for sx in (-1.0, 1.0):
                drawn_box(mesh, 'wood', (x + sx, y - 0.8, z + 1.2), (0.08, 0.08, 2.3), 0, P['wood'])
        k += 1
    with mesh.part('wood'):                       # the crates by the slipway (the fair's timber steps at the church porch are in church.py)
        for (x, y) in ((40.5, yf(40.5) + 1.2), (44, yf(44) + 1.6)):
            mesh.box((x, y, 1.6), (1.2, 1.2, 1.2), 0.3, (0.8, 0.7, 0.45))


def hung(mesh, faces, ground):
    """A only: the bunting (spec.FAIR_LINES) and the quay's bulbs (spec.FAIR bulb), each held by what is drawn. `faces`: drawn.Faces; `ground(x, y, z, below,
    above)`: the floor near a place (world.objects). Returns the names of the lines an end of which found neither a wall nor a floor: the checks hold it empty."""
    f = spec.FAIR
    homeless = []
    for k, (a, b, sag) in enumerate(spec.FAIR_LINES):
        ends = []
        for e, other in ((np.array(a, float), np.array(b, float)), (np.array(b, float), np.array(a, float))):
            u = np.r_[(e - other)[:2] / np.linalg.norm((e - other)[:2]), 0.0]          # out past this end, along the line
            t = faces.first(e - u * f['back'], u, f['back'] + f['reach'])
            if t is not None:                                                          # a wall behind the end: a hook on its face
                q = e + u * (t - f['back'])
                with mesh.part('iron', False):
                    mesh.box((q[0] - u[0] * 0.05, q[1] - u[1] * 0.05, q[2]), (0.12, 0.06, 0.06), math.atan2(u[1], u[0]), (0.2, 0.18, 0.16))
                ends.append(q - u * 0.08)
                continue
            lo, hi = f['pole']
            at = ground(e[0], e[1], e[2] - 0.5 * (lo + hi), below=0.5 * (hi - lo), above=0.5 * (hi - lo))
            if at is None:
                break
            with mesh.part('wood', False):                                             # no wall: a fair pole from the floor
                mesh.cyl((at[0], at[1]), 0.07, 0.05, at[2], e[2] + 0.15, tuple(np.array(P['wood']) * 0.8), n=8)
            ends.append(np.array([at[0], at[1], e[2]]))
        if len(ends) < 2:
            homeless.append('fair line %d' % k)
            continue
        bunting(mesh, ends[0], ends[1], sag)
    bl = f['bulb']
    held = []
    for x in np.arange(bl['x'][0], bl['x'][1], bl['step']):                           # fair lights: small warm bulbs along the quay, high on the facades
        e = np.array([x, yf(x) + bl['off'], bl['z'] + bl['wave'] * math.sin(x * 0.9)])
        t = faces.first(e - np.array([0.0, f['back'], 0.0]), np.array([0.0, 1.0, 0.0]), f['back'] + bl['reach'])
        if t is None:
            continue                                                                   # a lane's mouth: no facade, no bulb
        face = e + np.array([0.0, t - f['back'], 0.0])
        b = face - np.array([0.0, bl['arm'], 0.0])
        with mesh.part('iron', False):                                                 # the arm it hangs on
            mesh.tube(tuple(face), (b[0], b[1], b[2] + 0.05), 0.012, 0.012, (0.2, 0.18, 0.16), n=4, cap=False)
        mesh.box(tuple(b), (0.09, 0.09, 0.09), 0, (1.0, 0.85, 0.5), e=0.9)
        held.append(b)
    with mesh.part('iron', False):                                                     # the wire from arm to arm, sagging a little; none across a gap of the row
        for a, b in zip(held, held[1:]):
            if np.linalg.norm(b - a) > bl['span']:
                continue
            top_a, top_b = (a[0], a[1], a[2] + 0.05), (b[0], b[1], b[2] + 0.05)
            mid = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2]) + 0.05 - 0.08)
            mesh.tube(top_a, mid, 0.008, 0.008, (0.2, 0.18, 0.16), n=3, cap=False)
            mesh.tube(mid, top_b, 0.008, 0.008, (0.2, 0.18, 0.16), n=3, cap=False)
    return homeless
