"""The fair of the evening of A: stalls on the market square, bunting, small lights along the quay, crates.

What hangs is held (docs/DESIGN.md 7.10): each end of a line of bunting is a hook on the wall that is drawn behind it, else a fair pole stood on the floor
under it; each bulb of the quay hangs on an arm from the facade behind it. Until 2026-12-14 the lines were pairs of end points written here as numbers, on the
generator's walls of that day: after the art replaced the houses most ended in the air, and the 23 m line over the square always had.
"""
import contextlib
import math

import numpy as np

from .. import terrain as T, spec
from ..mesh import P
from .blocks import tone
from .houses import drawn_box

yf = T.quay_face


FAIR_STRIPES = [(0.82, 0.22, 0.18), (0.95, 0.88, 0.70), (0.2, 0.42, 0.55), (0.92, 0.72, 0.22)]
CRATE_WOODS = [(0.62, 0.48, 0.32), (0.50, 0.37, 0.27), (0.44, 0.56, 0.62)]                        # two woods and the faded blue of the fish crates (art/harbour/kit.py CRATE, CRATE_B)
FAIR_FRUIT = [(0.95, 0.55, 0.12), (0.95, 0.85, 0.25), (0.45, 0.62, 0.22)]                         # oranges, lemons, greens (art/market/props.py FRUIT)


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


def crate_stack(mesh, centre, ang, size, z0, z1, rng, cloth=False):
    """A block of the fair's crates stacked from z0 to z1 (spec.CRATE_STACK), `size` along and across its own axes, turned by `ang` about `centre`.
    The block itself is the collider, so the way over it is that of one box; what is drawn is whole crates inside it, each of slats round what it holds:
    its own tone of wood, a few of the faded blue of the fish crates, in some the colour of fruit between the boards. `cloth`: a striped cloth of the fair is
    thrown over the front edge (the side of -v)."""
    s = spec.CRATE_STACK
    ca, sa = math.cos(ang), math.sin(ang)

    def pt(u, v):
        return centre[0] + u * ca - v * sa, centre[1] + u * sa + v * ca

    def put(u0, u1, v0, v1, a, b, col):
        mesh.box((*pt(0.5 * (u0 + u1), 0.5 * (v0 + v1)), 0.5 * (a + b)), (u1 - u0, v1 - v0, b - a), ang, col, bottom=False)

    half = 0.5 * np.array(size)
    with mesh.part('wood'), mesh.collider():
        put(-half[0], half[0], -half[1], half[1], z0 - 0.3, z1, P['wood'])
    along, across, layers = (math.ceil(whole / one - 0.25) for whole, one in zip((*size, z1 - z0), s['size']))
    du, dv, dz = size[0] / along, size[1] / across, (z1 - z0) / layers
    b, step = s['board'], dz / s['slats']
    for k in range(layers):
        for i in range(along):
            for j in range(across):
                m = rng.uniform(0.004, s['apart'], 4)
                u0, u1 = -half[0] + i * du + m[0], -half[0] + (i + 1) * du - m[1]
                v0, v1 = -half[1] + j * dv + m[2], -half[1] + (j + 1) * dv - m[3]
                a, top = z0 + k * dz, z0 + (k + 1) * dz - 0.006
                wood = tone(CRATE_WOODS[rng.choice(len(CRATE_WOODS), p=s['woods'])], rng.uniform(0.88, 1.12))
                fruit = FAIR_FRUIT[rng.integers(len(FAIR_FRUIT))] if rng.random() < s['fruit'] else None
                with mesh.part('trim' if fruit else 'wood', False):                                      # what is seen between the boards: the fruit, or the dark inside
                    put(u0 + b, u1 - b, v0 + b, v1 - b, a, top - b, tone(fruit, 0.7) if fruit else tone(wood, 0.32))
                with mesh.part('wood', False):
                    for x0, x1, y0, y1, seen in ((u0, u0 + b, v0, v1, i == 0), (u1 - b, u1, v0, v1, i == along - 1), (u0, u1, v0, v0 + b, j == 0), (u0, u1, v1 - b, v1, j == across - 1)):
                        for n in range(s['slats'] if seen else 0):                                       # the boards of the sides that are seen
                            put(x0, x1, y0, y1, a + n * step, a + (n + 1) * step - (s['gap'] if n < s['slats'] - 1 else 0.006), tone(wood, rng.uniform(0.97, 1.03)))
                    if k == layers - 1:                                                                  # the lid of the top ones, which is walked on
                        w = (v1 - v0) / s['lid']
                        for q in range(s['lid']):
                            put(u0, u1, v0 + q * w + 0.008, v0 + (q + 1) * w - 0.008, top - b, top, tone(wood, rng.uniform(1.02, 1.1)))
    if cloth:                                                                                            # a strip on the top, one that hangs in folds down the front
        wide, drop = s['cloth']
        u = np.linspace(-0.5 * wide, 0.5 * wide, 9) + rng.uniform(-0.1, 0.1)
        out = 0.03 + 0.03 * (np.arange(9) % 2)
        with mesh.part('cloth', False):
            for n in range(8):
                back = [(*pt(u[n + e], -half[1] + 0.55 * wide), z1 + 0.012) for e in (0, 1)]
                edge = [(*pt(u[n + e], -half[1] - out[n + e]), z1 + 0.012) for e in (0, 1)]
                foot = [(*pt(u[n + e], -half[1] - out[n + e] - 0.02), z1 - drop) for e in (0, 1)]
                mesh.quad(edge[0], edge[1], back[1], back[0], FAIR_STRIPES[n % 2], 0, 0.7)
                mesh.quad(foot[0], foot[1], edge[1], edge[0], FAIR_STRIPES[n % 2], 0, 0.7)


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
    """Stalls and crates (what hangs is `hung`, made once the faces it hangs on are). `art_stalls`: the stalls of the square are drawn by art (spec.ART pieces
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
    rng = np.random.default_rng(35)
    for c in spec.SLIP_CRATES:
        crate_stack(mesh, (c['x'], yf(c['x']) + c['off']), c['turn'], c['size'], spec.QUAY_Z, spec.QUAY_Z + c['high'], rng)


def hung(mesh, faces, ground):
    """The bunting (spec.FAIR_LINES) and the quay's bulbs (spec.FAIR bulb), each held by what is drawn. `faces`: drawn.Faces; `ground(x, y, z, below,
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
            with mesh.part('wood', True):                                              # no wall: a fair pole from the floor, which stops the body and the camera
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
