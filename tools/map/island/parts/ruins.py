"""What the storm did, in B, to two houses of the harbour (docs/DESIGN.md 14, map v5): a way that only B has.

    corner house   A: a roof terrace level with the lane (houses.house, a walkable flat roof). B: its south half has fallen: a ramp of rubble from the quay to the first
                   floor (4.3 m), the north half open to the sky with its back wall standing 1.7 m over the floor (a ledge, and the lane is 1.35 m over that).
    east shed      A: a boat shed with a roof that is walked. B: it has fallen in: a ramp of rubble from the quay up to the level of the roofs of the sheds beside it.
    middle shed    A: a boat shed with a roof that is walked. B: its roof has fallen in west of spec.SHED2_FALL: a gap of 4 m to the first shed, crossed only by a plank
                   that lasted (P1); what is left at its east end stands to the roof and joins the back of the east shed.
Each is a Mesh builder in the frame of its building (blocks.Frame). Heights and sizes are those of spec.
"""
import math
import numpy as np

from .. import spec
from ..mesh import P, plaster
from .blocks import Frame, debris_box, tone


def timber_on_slope(mesh, f, u, v, length, turn, thick, us, vs, za, zb, col):
    """A timber thrown down on a ramp of rubble, lying on it: centred at (u, v) of the frame f, turned `turn` from its u, `thick` square; the ramp
    spans us (u from .. to) and rises from za at vs[0] to zb at vs[1] (level past either end). Each end is laid on the ramp where it falls (held
    inside its sides), so the timber follows the slope instead of standing off it at one end, as a box turned at random did."""
    def on_ramp(uu, vv):
        uu = min(max(uu, us[0]), us[1])
        return f.pt(uu, vv), za + (zb - za) * min(max((vv - vs[0]) / (vs[1] - vs[0]), 0.0), 1.0) + thick / 2
    du, dv = math.cos(turn) * length / 2, math.sin(turn) * length / 2
    (p0, z0), (p1, z1) = on_ramp(u - du, v - dv), on_ramp(u + du, v + dv)
    mesh.tube((p0[0], p0[1], z0), (p1[0], p1[1], z1), thick / 2, thick / 2, col, n=4)


def corner_house_b(mesh, b, rng):
    """The corner house after the storm."""
    f = Frame(b)
    c, R = spec.CORNER, spec.RUINS['corner']
    w, d, z1 = b['w'], b['d'], c['floor1']
    t, z0 = R['wall'], R['foot']
    wall = plaster((0.86, 0.72, 0.52), rng)
    wall = tone(wall, 0.62)                                              # B: the moon and the damp
    rub = tuple(np.array(P['stone']) * 0.7)
    h = w / 2
    ramp_v0, ramp_v1 = R['ramp']
    sv, sz = R['stump']
    with mesh.part('debris'):
        f.ramp(mesh, -h + t, h - t, ramp_v0, ramp_v1, spec.QUAY_Z, z1, z0, rub, tone(P['stone'], 0.6))   # the rubble: from the quay to the first floor
        f.box(mesh, -h, h, ramp_v1, d, z0, z1, rub, tone(P['stone'], 0.62))                               # the first floor, a room with no roof
    with mesh.part('plaster'):
        f.box(mesh, -h, -h + t, 0.0, d, z0, z1 + R['side'], wall)                                         # the west wall stands
        f.box(mesh, h - t, h, 0.0, sv, z0, sz, wall)                                                      # the east wall: a broken stump along the ramp ...
        f.box(mesh, h - t, h, sv, d, z0, z1 + R['side'], wall)                                            # ... and standing again over the floor
        f.box(mesh, -h, h, d - R['back'], d, z0, z1 + c['ledge'], wall)                                   # the back wall, 1.7 m over the floor: the ledge to the lane
    with mesh.part('wood', False):
        for k in range(7):                                                                                # timbers thrown on the rubble
            u = rng.uniform(-h + 0.5, h - 0.5); v = rng.uniform(ramp_v0 + 0.5, ramp_v1)
            timber_on_slope(mesh, f, u, v, rng.uniform(1.6, 3.0), rng.uniform(0, 3.14), 0.16, (-h + t, h - t), (ramp_v0, ramp_v1), spec.QUAY_Z, z1,
                            tone(P['wood'], rng.uniform(0.5, 0.8)))
    with mesh.part('stone', False):
        for k in range(5):
            u = rng.uniform(-h + 0.6, h - 0.6); v = rng.uniform(ramp_v0 + 0.3, ramp_v1 - 0.2)
            z = spec.QUAY_Z + (z1 - spec.QUAY_Z) * (v - ramp_v0) / (ramp_v1 - ramp_v0) + 0.2
            p = f.pt(u, v)
            debris_box(mesh, (p[0], p[1], z), (rng.uniform(0.4, 0.8), rng.uniform(0.3, 0.6), 0.35), f.ang, rng)


def middle_shed_b(mesh, b, rng):
    """The second boat shed after the storm: the east end stands to the roof, the rest is a shell of low walls round a heap of its roof. No wall of the shell is higher than
    a clamber from the heap, and none reaches the roofs: a wall top would be a beam across the gap."""
    f = Frame(b)
    z1 = spec.SHEDROOF_Z
    h = b['w'] / 2
    u = spec.SHED2_FALL
    R = spec.RUINS['shed2']
    t, z0, d = R['wall'], R['foot'], b['d']
    wall = tone(plaster((0.58, 0.48, 0.40), rng), 0.6)
    rub = tuple(np.array(P['stone']) * 0.66)
    with mesh.part('plaster'):
        f.box(mesh, u, h, 0.0, d, z0, z1, wall, tuple(np.array(P['flat']) * 0.6))           # the east end, standing to the roof
        f.box(mesh, -h, u, d - t, d, z0, R['back'], wall)                                    # stumps of the back, west and front walls
        f.box(mesh, -h, -h + t, 0.0, d - t, z0, R['west'], wall)
        f.box(mesh, -h + t, u, 0.0, t, z0, R['front'], wall)
    with mesh.part('debris'):
        f.box(mesh, -h + t, u, t, d - t, z0, R['heap'], rub, tone(P['stone'], 0.62))         # the heap of the fallen roof
    with mesh.part('wood', False):                                                          # its beams, drawn only
        for k in range(5):
            p = f.pt(rng.uniform(-h + 0.8, u - 0.6), rng.uniform(0.8, b['d'] - 0.8))
            mesh.box((p[0], p[1], 1.7), (rng.uniform(1.6, 3.0), 0.16, 0.16), f.ang + rng.uniform(0, 3.14), tone(P['wood'], rng.uniform(0.5, 0.8)),
                     tilt=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)))


def east_shed_b(mesh, b, rng):
    """The east boat shed after the storm: its roof down, a slope of rubble from the quay to the roofs of the sheds beside it."""
    f = Frame(b)
    r = spec.EAST_SHED_RAMP
    R = spec.RUINS['shed3']
    t, z0 = R['wall'], R['foot']
    z1 = spec.SHEDROOF_Z
    wall = tone(plaster((0.58, 0.48, 0.40), rng), 0.6)
    rub = tuple(np.array(P['stone']) * 0.66)
    h = b['w'] / 2
    u0, u1 = h - (r['u1'] - r['u0']) - t, h - t
    with mesh.part('debris'):
        f.ramp(mesh, u0, u1, r['v0'], r['v1'], spec.QUAY_Z, z1, z0, rub, tone(P['stone'], 0.6))          # the ramp, on the east side of the shed
        f.box(mesh, -h, h, r['v1'], b['d'], z0, z1, rub, tone(P['stone'], 0.62))                          # the level of the roofs, where the back of the shed was
    with mesh.part('plaster'):
        f.box(mesh, -h, -h + t, 0.0, R['west'][0], z0, R['west'][1], wall)                                # stumps of its walls
        f.box(mesh, u0 - t, u0, 0.0, r['v1'] - R['inner'][0], z0, R['inner'][1], wall)
    with mesh.part('wood', False):
        for k in range(6):
            u = rng.uniform(u0 + 0.2, u1 - 0.2); v = rng.uniform(r['v0'] + 0.6, r['v1'])
            timber_on_slope(mesh, f, u, v, rng.uniform(1.4, 2.8), rng.uniform(0, 3.14), 0.14, (u0, u1), (r['v0'], r['v1']), spec.QUAY_Z, z1,
                            tone(P['wood'], rng.uniform(0.5, 0.8)))
