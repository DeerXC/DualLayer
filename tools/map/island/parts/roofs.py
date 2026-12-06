"""The second street of the harbour (docs/DESIGN.md 14, map v5): what stands on the roofs and between the levels, as solids the body climbs.

    crate_ladder   A: the fair's crates stacked from the quay to the roof of the second shed (each 1.5 m over the last: the clamber)
    net_poles      both: tarred poles hung with nets round the back and the west of the roof of the first shed (P1)
    hung_net, rope_with_floats   how a net hangs: strips in folds from a sagging rope with cork floats
    net_rack       A: the fair's nets on a rack of raw timber across the roof of the first shed: it shuts that roof off in A; gone in B (P1)
    loft           the net loft, a hut on the roof of the first shed: three walls over 2.6 m (closed), a roof, a door toward the roofs
    raft           A: the fair's boats rafted at the pier end, a step (0.2 m) from the deck and a ledge (1.1 m) under the mole
    orchard        the three terraces of the orchard over the warehouse lane: dry-stone walls, 1.3 to 1.7 m each (ledges), a floor of earth
"""
import numpy as np
from shapely.geometry import box as sbox

from .. import spec
from ..mesh import P
from .blocks import Frame, tone
from .boats import rafted


def crate_ladder(mesh, shed, rng):
    """The crates of A, stacked against the front of the second shed: two blocks, 1.5 m and 1.5 m, and the roof 1.3 m over the last."""
    f = Frame(shed)
    for k, c in enumerate(spec.CRATES):
        col = tone(P['wood'], 0.9 + 0.1 * k)
        with mesh.part('wood'):
            f.box(mesh, c['u0'], c['u1'], c['v0'], c['v1'], 0.4, c['top'], col, tone(P['wood'], 1.15))
        with mesh.part('iron', False):                                                    # the hoops
            for z in (c['top'] - 0.45, c['top'] - 1.05):
                if z > 0.8:
                    f.box(mesh, c['u0'] - 0.02, c['u1'] + 0.02, c['v0'] - 0.02, c['v1'] + 0.02, z, z + 0.07, P['dark'])


def loft(mesh, shed, moment, rng):
    """The net loft on the roof of the first shed. A: nets hung to dry across its door. B: the nets gone, their hooks rusted."""
    f = Frame(shed)
    z0 = spec.SHEDROOF_Z
    l = spec.LOFT
    z1 = z0 + l['wall']
    wall = tone(P['wood'], 0.8 if moment == 'A' else 0.5)
    t = 0.3
    with mesh.part('wood'):
        f.box(mesh, l['u0'], l['u0'] + t, l['v0'], l['v1'], z0, z1, wall)                  # west
        f.box(mesh, l['u1'] - t, l['u1'], l['v0'], l['v1'], z0, z1, wall)                  # east
        f.box(mesh, l['u0'], l['u1'], l['v1'] - t, l['v1'], z0, z1, wall)                  # north
        d0, d1 = l['door']
        f.box(mesh, l['u0'], d0, l['v0'], l['v0'] + t, z0, z1, wall)                       # south, with the door between
        f.box(mesh, d1, l['u1'], l['v0'], l['v0'] + t, z0, z1, wall)
        f.box(mesh, d0, d1, l['v0'], l['v0'] + t, z0 + 2.2, z1, wall)
        f.box(mesh, l['u0'] - 0.3, l['u1'] + 0.3, l['v0'] - 0.3, l['v1'] + 0.3, z1, z1 + 0.3, tone(P['roof'][1], 0.9 if moment == 'A' else 0.6))   # the roof
    with mesh.part('iron', False):
        for k in range(5):                                                                 # the hooks of the nets on the back wall
            u = l['u0'] + 0.6 + k * 0.62
            p = f.pt(u, l['v1'] - t - 0.05)
            mesh.box((p[0], p[1], z0 + 1.9), (0.08, 0.14, 0.08), f.ang, tuple(np.array(P['dark']) * (1.0 if moment == 'A' else 1.6)))
    if moment == 'A':
        with mesh.part('wood', False):                                                     # the pole the nets hang from, on two brackets out from the wall
            a, b = f.pt(-1.1, l['v0'] - 0.45), f.pt(1.1, l['v0'] - 0.45)
            mesh.tube((a[0], a[1], z0 + 2.33), (b[0], b[1], z0 + 2.33), 0.04, 0.04, tone(P['wood'], 0.7), n=6)
            for u in (-1.0, 1.0):
                w, o = f.pt(u, l['v0']), f.pt(u, l['v0'] - 0.45)
                mesh.tube((w[0], w[1], z0 + 1.9), (o[0], o[1], z0 + 2.33), 0.03, 0.03, tone(P['wood'], 0.7), n=5)
        with mesh.part('cloth', False):                                                    # nets hung across the door from the pole
            for k in range(3):
                p = f.pt(-0.6 + 0.6 * k, l['v0'] - 0.45)
                mesh.quad((p[0] - 0.3, p[1] - 0.05, z0 + 2.3), (p[0] + 0.3, p[1] + 0.05, z0 + 2.3), (p[0] + 0.25, p[1], z0 + 0.7), (p[0] - 0.25, p[1], z0 + 0.7), (0.62, 0.56, 0.44))


def hung_net(mesh, a, b, side, top, low, col, rng, torn):
    """Net hung from a rope between the points a and b (x, y), on the face of a wall that looks toward `side` (a unit vector across the line): strips of
    NETS['strip'] metres, the rope sagging between a and b, each strip ending at its own height over `low` (a net hangs in folds, not as a sheet). `torn`: a
    strip in four is gone and the rest are torn short (B). Drawn on both faces, since a net is seen from both."""
    n = spec.NETS
    a = np.asarray(a, float); b = np.asarray(b, float); off = np.asarray(side, float) * 0.04
    count = max(1, int(round(np.linalg.norm(b - a) / n['strip'])))
    for k in range(count):
        if torn and rng.random() < 0.25:
            continue
        t0, t1 = k / count, (k + 1) / count
        p0, p1 = a + (b - a) * t0 + off, a + (b - a) * t1 + off
        s0, s1 = top - n['sag'] * 4 * t0 * (1 - t0), top - n['sag'] * 4 * t1 * (1 - t1)
        foot = low + rng.uniform(0.0, 0.5) + (rng.uniform(0.0, (top - low) * n['ragged'] * 2) if torn else 0.0)
        c = tone(col, rng.uniform(0.8, 1.1))                                                   # each strip its own fold of light
        q = [(p0[0], p0[1], s0), (p1[0], p1[1], s1), (p1[0], p1[1], foot - 0.15 * (k % 2)), (p0[0], p0[1], foot)]
        mesh.quad(*q, c)
        mesh.quad(q[3], q[2], q[1], q[0], c)


def rope_with_floats(mesh, a, b, z, col, rng, cork=True):
    """The rope along the top of a net between two poles, sagging NETS['sag'], with a cork float each NETS['float_every'] metres on it."""
    n = spec.NETS
    a = np.asarray(a, float); b = np.asarray(b, float)
    pts = [(a + (b - a) * t, z - n['sag'] * 4 * t * (1 - t)) for t in np.linspace(0, 1, 5)]
    for (p, h), (q, g) in zip(pts, pts[1:]):
        mesh.tube((p[0], p[1], h), (q[0], q[1], g), 0.02, 0.02, (0.32, 0.27, 0.22), n=4, cap=False)
    if not cork:
        return
    count = int(np.linalg.norm(b - a) / n['float_every'])
    d = (b - a) / max(np.linalg.norm(b - a), 1e-9)
    for k in range(1, count):
        t = k / count
        p = a + (b - a) * t; h = z - n['sag'] * 4 * t * (1 - t)
        mesh.tube((p[0] - d[0] * 0.07, p[1] - d[1] * 0.07, h), (p[0] + d[0] * 0.07, p[1] + d[1] * 0.07, h), 0.055, 0.055, tone(col, rng.uniform(0.85, 1.1)), n=6)


def net_poles(mesh, shed, moment, rng):
    """Tarred poles hung with nets round the back, the west and the north of the east side of the roof of the first shed, in both moments (tarred timber lasts: 9.3). They are
    walls (4.8 m) between that roof, with the loft on it, and the lane behind and the sea roof beside it, so that the roof is reached only over the plank of P1 in B.
    The solid is a thin wall in the colour of nets packed close; in front of it and behind it stand the round poles, the ropes with their corks and the nets hung in strips."""
    f = Frame(shed)
    r = spec.NET_POLES
    n = spec.NETS
    z0 = spec.SHEDROOF_Z
    z1 = z0 + r['top']
    t = 0.12
    net = (0.62, 0.56, 0.44) if moment == 'A' else (0.34, 0.33, 0.33)
    with mesh.part('cloth'):                                                                # the solid: thin walls along the back, the west and the north of the east
        f.box(mesh, r['west'], r['east'], r['back'], r['back'] + t, z0 - 0.3, z1, tone(net, 0.45))
        f.box(mesh, r['west'], r['west'] + t, r['front'], r['back'], z0 - 0.3, z1, tone(net, 0.45))
        f.box(mesh, r['east'] - t, r['east'], r['side'], r['back'], z0 - 0.3, z1, tone(net, 0.45))   # the lane cannot be jumped from onto the roof
    runs = [((r['west'] + t / 2, r['front']), (r['west'] + t / 2, r['back'] + t / 2)),           # (u, v) ends of each line of poles
            ((r['west'] + t / 2, r['back'] + t / 2), (r['east'] - t / 2, r['back'] + t / 2)),
            ((r['east'] - t / 2, r['back'] + t / 2), (r['east'] - t / 2, r['side']))]
    pole = tone(P['dark'], 1.2 if moment == 'A' else 0.9)
    cork = (0.80, 0.56, 0.30) if moment == 'A' else (0.45, 0.40, 0.34)
    for (u0, v0), (u1, v1) in runs:
        a, b = f.pt(u0, v0), f.pt(u1, v1)
        side = (b - a) / np.linalg.norm(b - a); side = np.array([-side[1], side[0]])
        count = max(1, int(round(np.linalg.norm(b - a) / n['pole_every'])))
        posts = [a + (b - a) * k / count for k in range(count + 1)]
        with mesh.part('wood', False):                                                      # the tarred poles, round, each leaning a little its own way
            for p in posts:
                lean = rng.normal(0.0, 0.04, 2)
                mesh.tube((p[0], p[1], z0 - 0.3), (p[0] + lean[0], p[1] + lean[1], z1 + n['pole_over']), 0.09, 0.07, tone(pole, rng.uniform(0.9, 1.1)), n=7)
        with mesh.part('cloth', False):
            for p, q in zip(posts, posts[1:]):
                rope_with_floats(mesh, p, q, z1 + 0.05, cork, rng, cork=moment == 'A' or rng.random() < 0.5)
                for s in (1.0, -1.0):
                    hung_net(mesh, p, q, side * s * (t / 2 + 0.02) / 0.04, z1 + 0.03, z0 + 0.6, net, rng, moment == 'B')


def net_rack(mesh, shed, rng):
    """A only: the fair's nets hung to dry on a rack of raw timber along the east edge of the roof of the first shed, from its front to the poles at its back. It is the wall
    that keeps the roof of the first shed (and the loft) out of reach in A, so that the loft is reached only in B, over the plank of P1 (docs/DESIGN.md 8.1). It stands a
    hand over the roof: a plank slides under it, a body does not. The solid is the nets folded over the rail; the trestles of raw timber and the rail stand through it."""
    f = Frame(shed)
    r = spec.NET_RACK
    n = spec.NETS
    z0 = spec.SHEDROOF_Z
    net = (0.66, 0.50, 0.34)
    with mesh.part('cloth'):
        f.box(mesh, r['u0'], r['u1'], r['v0'], r['v1'], z0 + r['gap'], z0 + r['top'], tone(net, 0.7), tone(net, 0.9))
    um = 0.5 * (r['u0'] + r['u1'])
    raw = tone(P['wood'], 1.15)
    count = max(1, int(round((r['v1'] - r['v0']) / n['pole_every'])))
    vs = np.linspace(r['v0'] + 0.1, r['v1'] - 0.1, count + 1)
    with mesh.part('wood', False):
        for v in vs:                                                                       # trestles: two legs splayed across the rack
            foot0, foot1, head = f.pt(r['u0'] - 0.25, v), f.pt(r['u1'] + 0.25, v), f.pt(um, v)
            for foot in (foot0, foot1):
                mesh.tube((foot[0], foot[1], z0), (head[0], head[1], z0 + r['top'] + 0.15), 0.06, 0.05, tone(raw, rng.uniform(0.85, 1.05)), n=6)
        a, b = f.pt(um, r['v0'] - 0.1), f.pt(um, r['v1'] + 0.1)                          # the rail the nets are thrown over
        mesh.tube((a[0], a[1], z0 + r['top'] + 0.08), (b[0], b[1], z0 + r['top'] + 0.08), 0.07, 0.07, raw, n=6)
    side = f.t                                                                            # across the rack (it runs along v)
    with mesh.part('cloth', False):
        for v0, v1 in zip(vs, vs[1:]):
            for s, u in ((-1.0, r['u0']), (1.0, r['u1'])):
                hung_net(mesh, f.pt(u, v0), f.pt(u, v1), side * s, z0 + r['top'] + 0.04, z0 + 0.45, net, rng, False)
            rope_with_floats(mesh, f.pt(r['u1'] + 0.06, v0), f.pt(r['u1'] + 0.06, v1), z0 + r['top'] - 0.2, (0.85, 0.3, 0.22), rng)


def raft(mesh, rng):
    """A only: the boats of the fair lashed together at the end of the pier."""
    r = spec.RAFT
    cx, cy = 0.5 * (r['x0'] + r['x1']), 0.5 * (r['y0'] + r['y1'])
    with mesh.part('wood'):
        mesh.box((cx, cy, 0.5 * (0.2 + r['top'])), (r['x1'] - r['x0'], r['y1'] - r['y0'], r['top'] - 0.2), 0.0, tone(P['wood'], 0.8), tone(P['wood'], 1.05))
    with mesh.part('wood', False):
        for k, x in enumerate(np.linspace(r['x0'] + 0.9, r['x1'] - 0.9, 3)):          # three hulls, bows to the sea, drawn on the raft
            rafted(mesh, x, cy, r['top'] - 0.05, [(0.78, 0.30, 0.22), (0.22, 0.42, 0.58), (0.9, 0.7, 0.2)][k])


def orchard_footprints():
    """(polygon, top) of each terrace: the ground under it is cut down to a metre under its top."""
    return [(sbox(t['x0'], t['y0'], t['x1'], t['y1']), t['top']) for t in spec.ORCHARD]


def orchard(mesh, rng):
    """The terraces of the orchard: a dry-stone wall each, taller than a step and shorter than a wall (7.4), a floor of earth."""
    for k, t in enumerate(spec.ORCHARD):
        cx, cy = 0.5 * (t['x0'] + t['x1']), 0.5 * (t['y0'] + t['y1'])
        base = t['top'] - 3.4
        stone = tone(P['stone'], 0.86 + 0.05 * k)
        with mesh.part('stone'):
            mesh.box((cx, cy, 0.5 * (base + t['top'] - 0.03)), (t['x1'] - t['x0'], t['y1'] - t['y0'], t['top'] - 0.03 - base), 0.0, stone, bottom=False)
        with mesh.part('grass'):
            mesh.box((cx, cy, t['top'] - 0.015), (t['x1'] - t['x0'] - 0.1, t['y1'] - t['y0'] - 0.1, 0.03), 0.0, tone(P['grass'], 0.92 - 0.05 * k), bottom=False)
