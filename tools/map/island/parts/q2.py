"""The second question on the island (docs/DESIGN.md 8.3): why could nobody get up?

The stall stair climbs from the market square to the hall lane between two houses, under a stone portal at their front on a level landing (a heavy thing is pushed on the level only). In A its lintel is cracked and held up by a timber prop (the mason will mend it after the fair);
in B the lintel has fallen and the portal is filled to its vault. What is made, and what is played (the things of the town file, src/scene/Things.h):

    lintel block   push the mason's stone block, set down on the landing, under the lintel beside the prop: in A the block stands there; in B the lintel stands, the fill is gone and the
                   stair is open (the short way from the market to the lanes), the lamp of the hall is lit
    apple crate    the first plan: push a crate of the fair's apples under it: in B the crate is rotted slats with a dark stain on the ground, and the fill stays

All sizes are those of spec (STALL) and the heights of 7.4: the fill is over 2.6 m (a wall), the block is 0.55 m (a ledge), the slats a step.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from .blocks import tone

STONE = tuple(np.array(P['stone']) * 0.88)


def portal_frame(t):
    """(centre xy, unit tangent up the stair, unit normal to its left, floor height, width) of the portal, from the carved stair."""
    w = next(x for x in t['ways'] if x['id'] == 'stallstair')
    i = int(spec.STALL['s'] / 0.5)
    p = w['p'][i]
    u = w['p'][i + 1] - w['p'][i - 1]
    u = u / np.linalg.norm(u)
    return p, u, np.array([-u[1], u[0]]), float(w['z'][i]), float(w['w'])


def at(f, a, b, z):
    """The island point at a along the stair and b across it, at height z."""
    p, u, n, _z, _w = f
    q = p + u * a + n * b
    return (float(q[0]), float(q[1]), float(z))


def portal_static(mesh, t, moment):
    """What stands at the portal whatever is done: the two jambs; in A the cracked lintel and the timber prop; in B the stub of the prop."""
    f = portal_frame(t)
    p, u, n, z, w = f
    S = spec.STALL
    ang = math.atan2(u[1], u[0])
    half_w = w / 2
    with mesh.part('stone'):
        for sg in (-1, 1):
            c = at(f, 0.0, sg * (half_w + S['jamb'] / 2), z - 0.4 + (S['height'] + 0.4) / 2)
            mesh.box(c, (S['depth'], S['jamb'], S['height'] + 0.4), ang, STONE, tone(P['stone'], 1.05))
        if moment == 'A':                                                                                     # the cracked lintel, in place
            c = at(f, 0.0, 0.0, z + 0.5 * (S['lintel_bottom'] + S['lintel_top']))
            mesh.box(c, (S['depth'], w + 2 * S['jamb'], S['lintel_top'] - S['lintel_bottom']), ang, tone(STONE, 0.95), tone(P['stone'], 1.0))
    if moment == 'A':
        with mesh.part('wood'):                                                                               # the prop: a post from the floor to the lintel
            c = at(f, 0.0, S['prop_b'], z + 0.5 * S['lintel_bottom'])
            mesh.box(c, (0.2, 0.2, S['lintel_bottom']), ang, tone(P['wood'], 0.8))
        with mesh.part('plaster', False):                                                                     # the crack: a dark line down the face of the lintel
            for k in range(4):
                c = at(f, -S['depth'] / 2 - 0.01, -0.9 + 0.55 * k, z + S['lintel_bottom'] + 0.25 + 0.07 * (k % 2))
                mesh.box(c, (0.02, 0.5, 0.05), ang, (0.18, 0.15, 0.14))
    else:
        with mesh.part('wood', False):                                                                        # the stub of the prop, grey and soft
            c = at(f, 0.0, S['prop_b'], z + 0.16)
            mesh.box(c, (0.2, 0.2, 0.32), ang, tone(P['wood'], 0.5))


def thing_box(state, moment, mat, c, half, yaw=0.0, look=''):
    return (state, moment, mat, c, half, yaw, look)                     # look: island/parts/looks.py


def stall_things(t):
    """The things of the question, as dicts for the town file (island coordinates: half is (along x, along y, up) of the box)."""
    f = portal_frame(t)
    p, u, n, z, w = f
    S = spec.STALL
    ang = math.atan2(u[1], u[0])
    out = []
    # --- the stone block of the mason's pile: it goes under the lintel
    bh = (0.3, 0.28, 0.27)
    goal = at(f, S['under'], S['block_b'], z + 0.27)
    px, py, _ = at(f, S['under'] - S['back'], S['block_b'], z + 0.27)                # on the landing in front of its place, turned as it will stand
    lintel = dict(name='lintel block', verb='push', handle=(px, py, z + 1.0), item='', after='',
                  text='THE MASON LOOKS UP, TAPS THE BLOCK. THAT WILL HOLD.', boxes=[
        thing_box(0, 'AB', 'block', (px, py, z + 0.27), bh, ang, 'stone block'),                                                                            # set down on the landing
        thing_box(0, 'B', 'rubble', at(f, 0.0, 0.0, z + 1.5), (S['depth'] / 2 + 0.1, w / 2 + 0.2, 1.9), ang),                               # B: the portal filled to its vault
        thing_box(0, 'B', 'rubble', at(f, -1.0, 0.1, z + 3.9), (0.7, 0.45, 0.25), ang + 0.4),                                           # ... and the fallen lintel on it
        thing_box(1, 'AB', 'block', goal, bh, ang, 'stone block'),                                        # under the lintel, beside the prop
        thing_box(1, 'B', 'stone', at(f, 0.0, 0.0, z + 0.5 * (S['lintel_bottom'] + S['lintel_top'])), (S['depth'] / 2, w / 2 + S['jamb'], 0.5 * (S['lintel_top'] - S['lintel_bottom'])), ang),   # B: the lintel stands
        thing_box(1, 'B', 'lamp', (14.1, -3.55, spec.SQUARE_Z + 4.6), (0.12, 0.12, 0.2)),                                                # the lamp of the hall is lit
    ])
    out.append(lintel)
    # --- the first plan: a crate of apples
    ax, ay, _ = at(f, S['under'] - S['back'], -S['block_b'] + 0.2, z + 0.27)                    # beside the block, in front of its own place
    out.append(dict(name='apple crate', verb='push', handle=(ax, ay, z + 1.0), item='', after='',
                    text='THE CRATE STANDS UNDER THE LINTEL. THE MASON SHAKES HIS HEAD: IT WILL NOT HOLD.', boxes=[
        thing_box(0, 'AB', 'crate', (ax, ay, z + 0.27), (0.27, 0.27, 0.27), ang, 'apple crate'),
        thing_box(1, 'A', 'crate', at(f, S['under'], -S['block_b'] + 0.2, z + 0.27), (0.27, 0.27, 0.27), ang, 'apple crate'),
        thing_box(1, 'B', 'slats', at(f, S['under'], -S['block_b'] + 0.2, z + 0.06), (0.32, 0.3, 0.06), ang),                                  # B: rotted slats and rusted nails ...
        thing_box(1, 'B', 'stain', at(f, S['under'], -S['block_b'] + 0.2, z + 0.01), (0.5, 0.5, 0.01), ang)]))                                  # ... and a dark stain on the ground
    return out
