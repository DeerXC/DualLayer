"""The second street of the harbour (docs/DESIGN.md 14, map v5): what stands on the roofs and between the levels, as solids the body climbs.

    crate_ladder   A: the fair's crates stacked from the quay to the roof of the second shed (each 1.5 m over the last: the clamber)
    net_poles      both: tarred poles hung with nets round the back and the west of the roof of the first shed (P1)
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
        with mesh.part('cloth', False):                                                    # nets hung across the door and over the roof edge
            for k in range(3):
                p = f.pt(-0.6 + 0.6 * k, l['v0'] - 0.45 - 0.1 * k)
                mesh.quad((p[0] - 0.3, p[1] - 0.05, z0 + 2.3), (p[0] + 0.3, p[1] + 0.05, z0 + 2.3), (p[0] + 0.25, p[1], z0 + 0.7), (p[0] - 0.25, p[1], z0 + 0.7), (0.62, 0.56, 0.44))


def net_poles(mesh, shed, moment):
    """Tarred poles hung with nets round the back, the west and the north of the east side of the roof of the first shed, in both moments (tarred timber lasts: 9.3). They are
    walls (4.8 m) between that roof, with the loft on it, and the lane behind and the sea roof beside it, so that the roof is reached only over the plank of P1 in B."""
    f = Frame(shed)
    r = spec.NET_POLES
    z0 = spec.SHEDROOF_Z
    z1 = z0 + r['top']
    pole = tone(P['dark'], 1.3 if moment == 'A' else 1.0)
    t = 0.12
    with mesh.part('wood'):                                                                 # the solid of the netting: thin walls along the back and the west
        f.box(mesh, r['west'], r['east'], r['back'], r['back'] + t, z0 - 0.3, z1, pole)
        f.box(mesh, r['west'], r['west'] + t, r['front'], r['back'], z0 - 0.3, z1, pole)
        f.box(mesh, r['east'] - t, r['east'], r['side'], r['back'], z0 - 0.3, z1, pole)        # the north of the east side: the lane cannot be jumped from onto the roof
    with mesh.part('cloth', False):                                                        # the nets drawn on them, ragged in B
        net = (0.62, 0.56, 0.44) if moment == 'A' else (0.30, 0.30, 0.32)
        for u in np.arange(r['west'] + 0.2, r['east'] - 0.6, 1.4):
            a = f.pt(u, r['back'] - 0.03); b = f.pt(u + 1.2, r['back'] - 0.03)
            mesh.quad((a[0], a[1], z1 - 0.2), (b[0], b[1], z1 - 0.2), (b[0], b[1], z0 + 0.8), (a[0], a[1], z0 + 0.8), net)


def net_rack(mesh, shed):
    """A only: the fair's nets hung to dry on a rack of raw timber along the east edge of the roof of the first shed, from its front to the poles at its back. It is the wall
    that keeps the roof of the first shed (and the loft) out of reach in A, so that the loft is reached only in B, over the plank of P1 (docs/DESIGN.md 8.1). It stands a
    hand over the roof: a plank slides under it, a body does not."""
    f = Frame(shed)
    r = spec.NET_RACK
    z0 = spec.SHEDROOF_Z
    with mesh.part('wood'):
        f.box(mesh, r['u0'], r['u1'], r['v0'], r['v1'], z0 + r['gap'], z0 + r['top'], tone(P['wood'], 1.1))
    with mesh.part('cloth', False):                                                        # the nets over it, on both faces
        for v in np.arange(r['v0'] + 0.4, r['v1'] - 0.4, 1.1):
            for u in (r['u0'] - 0.04, r['u1'] + 0.04):
                a = f.pt(u, v); b = f.pt(u, v + 0.9)
                mesh.quad((a[0], a[1], z0 + r['top'] - 0.1), (b[0], b[1], z0 + r['top'] - 0.1), (b[0], b[1], z0 + 0.5), (a[0], a[1], z0 + 0.5), (0.62, 0.56, 0.44))


def raft(mesh, rng):
    """A only: the boats of the fair lashed together at the end of the pier."""
    r = spec.RAFT
    cx, cy = 0.5 * (r['x0'] + r['x1']), 0.5 * (r['y0'] + r['y1'])
    with mesh.part('wood'):
        mesh.box((cx, cy, 0.5 * (0.2 + r['top'])), (r['x1'] - r['x0'], r['y1'] - r['y0'], r['top'] - 0.2), 0.0, tone(P['wood'], 0.8), tone(P['wood'], 1.05))
    with mesh.part('wood', False):
        for k, x in enumerate(np.linspace(r['x0'] + 0.9, r['x1'] - 0.9, 3)):          # three hulls, bows to the sea, drawn on the raft
            mesh.box((x, cy, r['top'] + 0.12), (1.3, 2.1, 0.26), 0.0, [(0.78, 0.30, 0.22), (0.22, 0.42, 0.58), (0.9, 0.7, 0.2)][k])
            mesh.box((x, cy - 0.5, r['top'] + 0.5), (0.08, 0.08, 1.0), 0.0, tone(P['wood'], 0.8))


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
