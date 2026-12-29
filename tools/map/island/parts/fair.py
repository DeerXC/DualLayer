"""The fair of the evening of A: stalls on the market square, bunting, small lights along the quay, crates.

What hangs is held (docs/DESIGN.md 7.10): each end of a line of bunting is a hook on the wall that is drawn behind it, else a fair pole stood on the floor
under it; each bulb of the quay hangs on an arm from the facade behind it. Until 2026-12-14 the lines were pairs of end points written here as numbers, on the
generator's walls of that day: after the art replaced the houses most ended in the air, and the 23 m line over the square always had.
"""
import math

import numpy as np

from .. import terrain as T, spec
from ..mesh import P
from . import stalls
from .blocks import tone

yf = T.quay_face


FAIR_STRIPES = [(0.82, 0.22, 0.18), (0.95, 0.88, 0.70), (0.2, 0.42, 0.55), (0.92, 0.72, 0.22)]
CRATE_WOODS = [(0.62, 0.48, 0.32), (0.50, 0.37, 0.27), (0.44, 0.56, 0.62)]                        # two woods and the faded blue of the fish crates (art/harbour/kit.py CRATE, CRATE_B)
FAIR_FRUIT = [(0.95, 0.55, 0.12), (0.95, 0.85, 0.25), (0.45, 0.62, 0.22)]                         # oranges, lemons, greens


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


def fair_crate(mesh, at, size, kind, wood, fill, seen, lid, rng):
    """One crate of `size` in a frame `at` (u, v -> x, y from its middle; its turn; its foot): 'slat' boards nailed to battens, light between them; 'plank' close boards in a frame with a brace across;
    'fish' two high boards with a hand hole. `fill`: the colour of what lies in it, or None for the dark; `seen`: its sides that are (-u, +u, -v, +v); `lid`: whether its top is."""
    s = spec.CRATE_STACK
    pt, ang, foot = at
    (hu, hv, high), b, w = (0.5 * size[0], 0.5 * size[1], size[2]), s['board'], s['batten']

    def side(k):
        """(u along the side, out from it) -> a box on the side k, its boards standing in by a batten's thickness."""
        half, depth = (hv, hu) if k < 2 else (hu, hv)
        sign = -1.0 if k % 2 == 0 else 1.0

        def put(a0, a1, o0, o1, z0, z1, col):
            a, o = 0.5 * (a0 + a1), sign * (depth - 0.5 * (o0 + o1))
            c, d = (pt(o, a), (o1 - o0, a1 - a0)) if k < 2 else (pt(a, o), (a1 - a0, o1 - o0))
            mesh.box((*c, foot + 0.5 * (z0 + z1)), (*d, z1 - z0), ang, col, bottom=False)
        return half, put

    dark = tone(wood, 0.26)
    with mesh.part('trim' if fill else 'wood', False):                                       # what is seen between the boards
        mesh.box((*pt(0.0, 0.0), foot + 0.5 * (high - 0.03)), (2 * hu - 5 * b, 2 * hv - 5 * b, high - 0.03), ang, tone(fill, 0.62) if fill else dark, bottom=False)
    rows, gap = {'slat': (s['slats'], s['gap']), 'plank': (4, 0.007), 'fish': (2, 0.035)}[kind]
    step = high / rows
    for k in (k for k in range(4) if seen[k]):
        half, put = side(k)
        with mesh.part('wood', False):
            for n in range(rows):
                z0, z1 = n * step + 0.5 * gap, (n + 1) * step - 0.5 * gap
                col = tone(wood, rng.uniform(0.92, 1.07))
                if kind == 'fish' and n == rows - 1:                                         # the hand hole is a gap in the upper board, a strip over it
                    for a0, a1, h0, h1 in ((-half, -0.13, z0, z1), (0.13, half, z0, z1), (-0.13, 0.13, z0, z0 + 0.3 * step), (-0.13, 0.13, z1 - 0.28 * step, z1)):
                        put(a0, a1, b, 2 * b, h0, h1, col)
                else:
                    put(-half, half, b, 2 * b, z0, z1, col)
            posts = (-half + 0.5 * w, half - 0.5 * w) + ((0.0,) if kind == 'slat' and half > 0.4 else ())
            for a in posts:                                                                  # the battens stand out over the boards
                put(a - 0.5 * w, a + 0.5 * w, 0.0, b, 0.0, high, tone(wood, 0.84))
            if kind == 'plank':
                for z0, z1 in ((0.0, w), (high - w, high)):
                    put(-half + w, half - w, 0.0, b, z0, z1, tone(wood, 0.86))
                a0, a1, z0, z1 = -half + w, half - w, w, high - w
                out = (-1.0 if k % 2 == 0 else 1.0) * ((hu if k < 2 else hv) - 0.004)            # the brace, from corner to corner of the frame
                up = 0.5 * w / math.cos(math.atan2(z1 - z0, a1 - a0))
                lo, hi = (np.array([*(pt(out, a) if k < 2 else pt(a, out)), foot + z]) for a, z in ((a0, z0), (a1, z1)))
                q = [lo - (0, 0, up), hi - (0, 0, up), hi + (0, 0, up), lo + (0, 0, up)]
                q[0][2], q[2][2] = max(q[0][2], foot + z0), min(q[2][2], foot + z1)
                q = q if k in (1, 2) else q[::-1]
                mesh.quad(*(tuple(c) for c in q), tone(wood, 0.9))
        with mesh.part('iron', False):                                                       # a nail head where a board crosses a batten
            for a in posts:
                for n in range(rows):
                    z = (n + 0.5) * step
                    put(a - 0.009, a + 0.009, -0.003, 0.003, z - 0.009, z + 0.009, (0.20, 0.17, 0.15))
    if lid:
        with mesh.part('wood', False):
            wide = 2 * hv / s['lid']
            for q in range(s['lid']):
                mesh.box((*pt(rng.uniform(-0.006, 0.006), -hv + (q + 0.5) * wide), foot + high - 0.5 * b + rng.uniform(-0.004, 0.0)), (2 * hu, wide - 0.012, b), ang, tone(wood, rng.uniform(0.96, 1.12)), bottom=False)
        with mesh.part('iron', False):
            for q in range(s['lid']):
                for e in (-1, 1):
                    mesh.box((*pt(e * (hu - 0.06), -hv + (q + 0.5) * wide), foot + high), (0.018, 0.018, 0.005), ang, (0.20, 0.17, 0.15), bottom=False)


def crate_stack(mesh, centre, ang, size, z0, z1, rng, cloth=False):
    """A block of the fair's crates stacked from z0 to z1 (spec.CRATE_STACK), `size` along and across its own axes, turned by `ang` about `centre`.
    The block itself is the collider, so the way over it is that of one box; what is drawn is whole crates inside it of three kinds (fair_crate), no two set down quite alike:
    its own tone of wood, a few of the faded blue of the fish crates, in some the colour of fruit between the boards. `cloth`: a striped cloth of the fair is
    thrown over the front edge (the side of -v)."""
    s = spec.CRATE_STACK
    ca, sa = math.cos(ang), math.sin(ang)

    def pt(u, v):
        return centre[0] + u * ca - v * sa, centre[1] + u * sa + v * ca

    half = 0.5 * np.array(size)
    with mesh.part('wood'), mesh.collider():
        mesh.box((*centre, 0.5 * (z0 - 0.3 + z1)), (*size, z1 - z0 + 0.3), ang, P['wood'], bottom=False)
    along, across, layers = (math.ceil(whole / one - 0.25) for whole, one in zip((*size, z1 - z0), s['size']))
    du, dv, dz = size[0] / along, size[1] / across, (z1 - z0) / layers
    for k in range(layers):
        for i in range(along):
            for j in range(across):
                m = rng.uniform(0.012, s['apart'], 4)
                u0, u1 = -half[0] + i * du + m[0], -half[0] + (i + 1) * du - m[1]
                v0, v1 = -half[1] + j * dv + m[2], -half[1] + (j + 1) * dv - m[3]
                turn = math.radians(rng.uniform(-s['turn'], s['turn']))
                c, ct, st = (0.5 * (u0 + u1), 0.5 * (v0 + v1)), math.cos(turn), math.sin(turn)
                blue = rng.random() < s['woods'][2]
                kind = 'fish' if blue else ('slat', 'plank', 'fish')[rng.choice(3, p=s['kinds'])]
                wood = tone(CRATE_WOODS[2] if blue else CRATE_WOODS[rng.integers(2)], rng.uniform(0.88, 1.12))
                fruit = FAIR_FRUIT[rng.integers(len(FAIR_FRUIT))] if kind == 'slat' and rng.random() < s['fruit'] else None
                place = lambda u, v, c=c, ct=ct, st=st: pt(c[0] + u * ct - v * st, c[1] + u * st + v * ct)
                fair_crate(mesh, (place, ang + turn, z0 + k * dz), (u1 - u0, v1 - v0, dz - 0.006), kind, wood, fruit, (i == 0, i == along - 1, j == 0, j == across - 1), k == layers - 1, rng)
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


def fair_things(mesh):
    """The stalls of the market square and the crates by the slipway (what hangs is `hung`, made once the faces it hangs on are)."""
    for k, (x, y, what, awning, foot) in enumerate(spec.SQUARE_STALLS):
        stalls.fair_stall(mesh, x, y, spec.SQUARE_Z, what, awning, np.random.default_rng(60 + k), *spec.SQUARE_COUNTER, foot=foot)
    rng = np.random.default_rng(35)
    for c in spec.SLIP_CRATES:
        crate_stack(mesh, (c['x'], yf(c['x']) + c['off']), c['turn'], c['size'], spec.QUAY_Z, spec.QUAY_Z + c['high'], rng)


def hung(mesh, faces, ground):
    """The bunting (spec.FAIR_LINES) and the quay's bulbs (spec.FAIR bulb), each held by what is drawn. `faces`: drawn.Faces; `ground(x, y, z, below,
    above)`: the floor near a place (world.objects). Returns the names of the lines an end of which found neither a wall nor a floor: the checks hold it empty."""
    f = spec.FAIR
    homeless, poles = [], set()                                                    # (two lines may share a pole)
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
            if (round(at[0], 1), round(at[1], 1)) not in poles:                        # no wall: a fair pole from the floor, which stops the body and the camera
                with mesh.part('wood', True):
                    mesh.cyl((at[0], at[1]), 0.07, 0.05, at[2], e[2] + 0.15, spec.FAIR['wood'], n=8)
                poles.add((round(at[0], 1), round(at[1], 1)))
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
