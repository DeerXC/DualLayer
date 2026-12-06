"""The dressed house: the pieces that make a box of plaster read as a built house, all drawn and none stood on (the walls and the roof stay the solids they were).

    quoins          stone blocks at the corners, long and short in turn on each face, a little proud of the plaster
    dressed_window  a stone surround proud of the wall (the glass lies back in it, so the surround casts its own shadow), a cross of bars, louvred shutters, a sill on brackets
    dressed_door    a surround with a keystone, a door of two panels set back, a fanlight, a step
    dressed_gable   the roof of rows of barrel tiles from eave to ridge, a ridge cap, boards along the eaves and the verges, rafter ends under the eaves, a gutter and
                    a downpipe, a round light in each gable

Every number is in spec.KIT. A house is dressed with its own generator, so dressing one house moves nothing in any other.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from .blocks import tone

K = spec.KIT


def flat(v):
    """The angle about z of a direction in the plan."""
    return math.atan2(v[1], v[0])


def quoins(mesh, corner, u1, u2, z0, z1, col):
    """Quoins at a corner where two faces meet: u1 and u2 run along the two faces away from the corner (each face's outward normal is minus the other's direction)."""
    q = K['quoin']
    n = max(1, int((z1 - z0) / q['course']))
    with mesh.part('stone', False):
        for k in range(n):
            z = z0 + (k + 0.5) * (z1 - z0) / n
            long_first = k % 2 == 0
            for u, out, length in ((u1, -u2, q['long'] if long_first else q['short']), (u2, -u1, q['short'] if long_first else q['long'])):
                c = corner + u * (length / 2 - q['proud']) + out * (q['proud'] / 2)
                mesh.box((c[0], c[1], z), (length, q['proud'] * 2, (z1 - z0) / n - q['joint']), flat(u), tone(col, 0.94 + 0.06 * (k % 3)))


def surround(mesh, c, u, nrm, x0, x1, z0, z1, side, proud, col):
    """A frame round an opening from x0 to x1 along u (from the point c) and from z0 to z1: two jambs and a head, `side` wide, `proud` out of the wall."""
    a = flat(u)
    for x in (x0 - side / 2, x1 + side / 2):
        p = c + u * x + nrm * (proud / 2)
        mesh.box((p[0], p[1], 0.5 * (z0 + z1)), (side, proud, z1 - z0), a, col)
    p = c + u * (0.5 * (x0 + x1)) + nrm * (proud / 2 + 0.01)
    mesh.box((p[0], p[1], z1 + side / 2), (x1 - x0 + 2 * side + 0.06, proud + 0.02, side), a, col)


def dressed_window(mesh, c, u, nrm, wz, hw, hh, lit, glass_col, shutter, frame, sill_col):
    """One window: the glass (lit, or two tones of the sky), a cross of bars, the surround, a keystone, the sill on two brackets, and louvred shutters folded back on the wall."""
    w = K['window']
    a = flat(u)
    with mesh.part('lit' if lit else 'glass', False):
        g0 = c - u * hw + nrm * 0.02; g1 = c + u * hw + nrm * 0.02
        if lit:
            mesh.quad((*g0, wz), (*g1, wz), (*g1, wz + 2 * hh), (*g0, wz + 2 * hh), glass_col, 1.0, 0.2, 0)
        else:
            mesh.quad((*g0, wz), (*g1, wz), (*g1, wz + hh * 1.1), (*g0, wz + hh * 1.1), glass_col, 0, 0.2, 0.3)
            mesh.quad((*g0, wz + hh * 1.1), (*g1, wz + hh * 1.1), (*g1, wz + 2 * hh), (*g0, wz + 2 * hh), (0.42, 0.40, 0.52), 0, 0.2, 0.3)
    with mesh.part('wood', False):                                                     # the cross of bars, a little in front of the glass
        p = c + nrm * 0.04
        mesh.box((p[0], p[1], wz + hh), (w['bar'], w['bar'], 2 * hh), a, tone(P['wood'], 0.5))
        mesh.box((p[0], p[1], wz + hh * 1.3), (2 * hw, w['bar'], w['bar']), a, tone(P['wood'], 0.5))
    with mesh.part('stone', False):
        surround(mesh, c, u, nrm, -hw, hw, wz, wz + 2 * hh, w['side'], w['proud'], frame)
        p = c + nrm * (w['proud'] / 2 + 0.03)                                          # the keystone, proud of the head
        mesh.box((p[0], p[1], wz + 2 * hh + w['side'] * 0.6), (w['side'] * 1.2, w['proud'] + 0.06, w['side'] * 1.5), a, tone(frame, 1.05))
        p = c + nrm * (w['sill'] / 2)
        mesh.box((p[0], p[1], wz - 0.04), (2 * hw + 2 * w['side'] + 0.14, w['sill'], 0.08), a, sill_col)
        for s in (-1, 1):                                                              # its brackets
            p = c + u * s * (hw - 0.05) + nrm * (w['sill'] * 0.4)
            mesh.box((p[0], p[1], wz - 0.15), (0.08, w['sill'] * 0.7, 0.14), a, tone(sill_col, 0.9))
    if shutter is not None:
        with mesh.part('shutter', False):
            for s in (-1, 1):
                x0, x1 = s * (hw + w['side'] + 0.02), s * (hw + w['side'] + 0.02 + hw)
                p = c + u * (0.5 * (x0 + x1)) + nrm * 0.03
                mesh.box((p[0], p[1], wz + hh), (abs(x1 - x0), 0.04, 2 * hh), a, shutter)
                for k in range(int(2 * hh / w['louvre'])):                                 # the louvres: a darker line every few centimetres
                    z = wz + (k + 0.5) * w['louvre']
                    q0 = c + u * (x0 + s * 0.04) + nrm * 0.052; q1 = c + u * (x1 - s * 0.04) + nrm * 0.052
                    mesh.quad((*q0, z), (*q1, z), (*q1, z + 0.018), (*q0, z + 0.018), tone(shutter, 0.6))


def dressed_door(mesh, c, u, nrm, zb, col):
    """A door: two panels set back in a stone surround with a keystone, a fanlight over it, a step before it."""
    d = K['door']
    a = flat(u)
    hw, h = d['width'] / 2, d['height']
    frame = tuple(np.array(P['stone']) * 1.1)
    with mesh.part('wood', False):
        p = c + nrm * 0.03
        mesh.box((p[0], p[1], zb + h / 2), (2 * hw, 0.04, h), a, col)
        for s in (-1, 1):                                                              # its two panels, darker, a little proud
            for z0, z1 in ((zb + 0.15, zb + h * 0.45), (zb + h * 0.52, zb + h - 0.15)):
                q = c + u * (s * hw / 2) + nrm * 0.055
                mesh.box((q[0], q[1], 0.5 * (z0 + z1)), (hw - 0.16, 0.02, z1 - z0), a, tone(col, 0.75))
        q = c + u * (hw - 0.12) + nrm * 0.08
        mesh.box((q[0], q[1], zb + h * 0.48), (0.05, 0.05, 0.05), a, P['dark'])
    with mesh.part('glass', False):
        g0 = c - u * hw + nrm * 0.02; g1 = c + u * hw + nrm * 0.02
        mesh.quad((*g0, zb + h + 0.05), (*g1, zb + h + 0.05), (*g1, zb + h + d['fan']), (*g0, zb + h + d['fan']), P['glass'], 0, 0.2, 0.3)
    with mesh.part('stone', False):
        surround(mesh, c, u, nrm, -hw, hw, zb, zb + h + d['fan'], d['side'], d['proud'], frame)
        mesh.box(tuple(c + u * 0.0 + nrm * (d['proud'] / 2 + 0.04)) + (zb + h + d['fan'] + d['side'] * 0.6,), (d['side'] * 1.3, d['proud'] + 0.08, d['side'] * 1.6), a, tone(frame, 1.05))
        mesh.box((c[0] + nrm[0] * d['step'] / 2, c[1] + nrm[1] * d['step'] / 2, zb - 0.06), (2 * hw + 0.5, d['step'], 0.12), a, tone(frame, 0.92))


def dressed_gable(mesh, ctr, ax, cr, L, half, ov, eave, hh, rcol, ruined, foot, rng):
    """The dress of a gable roof whose ridge runs along `ax` (half length L) over walls `half` either side of it, the roof `ov` beyond the walls: tiles, ridge cap, boards, rafter
    ends, a gutter and a downpipe on the low edges down to `foot`, a round light in each gable."""
    r = K['roof']
    e = half + ov
    sides = (1,) if ruined else (-1, 1)                                                  # B: one slope is gone; the dress goes with it
    for sg in sides:
        n3 = np.array([*(cr * sg * hh), e]); n3 /= np.linalg.norm(n3)                   # the outward normal of this slope
        lift = n3 * r['tile_r'] * 0.6
        with mesh.part('roof', False):
            s = -(L + ov) + r['tile_every'] / 2
            while s < L + ov:
                p0 = np.array([*(ctr + ax * s + cr * sg * e), eave]) + lift
                p1 = np.array([*(ctr + ax * s), eave + hh]) + lift
                mesh.tube(p0, p1, r['tile_r'], r['tile_r'], tone(rcol, rng.uniform(0.86, 1.08)), n=5, cap=True)
                s += r['tile_every']
        with mesh.part('wood', False):
            p = ctr + cr * sg * (e - 0.03)                                               # the board along the eave
            mesh.box((p[0], p[1], eave - r['board'] / 2), (2 * (L + ov), 0.05, r['board']), flat(ax), tone(P['wood'], 0.55))
            s = -L + 0.3
            while s < L:                                                                 # the rafter ends under the overhang
                p = ctr + ax * s + cr * sg * (half + ov / 2)
                mesh.box((p[0], p[1], eave - 0.08), (0.08, ov, 0.1), flat(ax), tone(P['wood'], 0.45))
                s += r['rafter_every']
        with mesh.part('iron', False):
            p0 = np.array([*(ctr - ax * (L + ov) + cr * sg * (e + 0.07)), eave - r['board'] * 0.7])
            p1 = np.array([*(ctr + ax * (L + ov) + cr * sg * (e + 0.07)), eave - r['board'] * 0.7])
            mesh.tube(p0, p1, 0.06, 0.06, tone(P['dark'], 1.6), n=6)                       # the gutter
            q = ctr + ax * (L - 0.15) + cr * sg * (half + 0.08)                             # the downpipe at one end, from the gutter down to the plinth
            mesh.tube((p1[0] - ax[0] * (ov + 0.15), p1[1] - ax[1] * (ov + 0.15), p1[2]), (*q, eave - r['board'] - 0.25), 0.04, 0.04, tone(P['dark'], 1.6), n=6)
            mesh.tube((*q, eave - r['board'] - 0.25), (*q, foot), 0.04, 0.04, tone(P['dark'], 1.6), n=6)
    with mesh.part('roof', False):
        p0 = np.array([*(ctr - ax * (L + ov)), eave + hh + 0.02]); p1 = np.array([*(ctr + ax * (L + ov)), eave + hh + 0.02])
        mesh.tube(p0, p1, r['ridge_r'], r['ridge_r'], tone(rcol, 0.8), n=6)                 # the ridge cap
    with mesh.part('wood', False):
        for sa in (-1, 1):                                                               # the boards along the verges, over the ends of the tiles
            for sg in sides:
                p0 = np.array([*(ctr + ax * sa * (L + ov) + cr * sg * e), eave - 0.02]); p1 = np.array([*(ctr + ax * sa * (L + ov)), eave + hh + 0.02])
                mesh.tube(p0, p1, 0.07, 0.07, tone(P['wood'], 0.55), n=4)
    for sa in (-1, 1):                                                                   # a round light in each gable, in a ring of stone
        c = ctr + ax * sa * (L + 0.02)
        zc = eave + (half * hh / e) * 0.42
        ring = [(c[0] + cr[0] * r['oculus'] * math.cos(t), c[1] + cr[1] * r['oculus'] * math.cos(t), zc + r['oculus'] * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)]
        with mesh.part('glass', False):
            for p, q in zip(ring, ring[1:]):
                if sa > 0:                                                               # wound to face out of its gable
                    mesh.tri((*c, zc), p, q, P['glass'], 0, 0.2)
                else:
                    mesh.tri((*c, zc), q, p, P['glass'], 0, 0.2)
        with mesh.part('stone', False):
            for p, q in zip(ring, ring[1:]):
                mesh.tube(p, q, 0.06, 0.06, tuple(np.array(P['stone']) * 1.1), n=4)
