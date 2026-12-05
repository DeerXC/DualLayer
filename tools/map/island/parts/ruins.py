"""What the storm did, in B, to two houses of the harbour (docs/DESIGN.md 14, map v5): a way that only B has.

    corner house   A: a roof terrace level with the lane (houses.house, a walkable flat roof). B: its south half has fallen: a ramp of rubble from the quay to the first
                   floor (4.3 m), the north half open to the sky with its back wall standing 1.7 m over the floor (a ledge, and the lane is 1.35 m over that).
    east shed      A: a boat shed with a roof that is walked. B: it has fallen in: a ramp of rubble from the quay up to the level of the roofs of the sheds beside it.
    middle shed    A: a boat shed with a roof that is walked. B: its roof has fallen in west of spec.SHED2_FALL: a gap of 4 m to the first shed, crossed only by a plank
                   that lasted (P1); what is left at its east end stands to the roof and joins the back of the east shed.
Each is a Mesh builder in the frame of its building (blocks.Frame). Heights and sizes are those of spec.
"""
import numpy as np

from .. import spec
from ..mesh import P, plaster
from .blocks import Frame, debris_box, tone


def corner_house_b(mesh, b, rng):
    """The corner house after the storm."""
    f = Frame(b)
    c = spec.CORNER
    w, d, z1 = b['w'], b['d'], c['floor1']
    wall = plaster((0.86, 0.72, 0.52), rng)
    wall = tone(wall, 0.62)                                              # B: the moon and the damp
    rub = tuple(np.array(P['stone']) * 0.7)
    h = w / 2
    ramp_v0, ramp_v1 = -2.2, 5.2
    with mesh.part('debris'):
        f.ramp(mesh, -h + 0.4, h - 0.4, ramp_v0, ramp_v1, 1.0, z1, 0.4, rub, tone(P['stone'], 0.6))      # the rubble: from the quay to the first floor
        f.box(mesh, -h, h, ramp_v1, d, 0.4, z1, rub, tone(P['stone'], 0.62))                              # the first floor, a room with no roof
    with mesh.part('plaster'):
        f.box(mesh, -h, -h + 0.4, 0.0, d, 0.4, z1 + 2.9, wall)                                            # the west wall stands
        f.box(mesh, h - 0.4, h, 0.0, 3.8, 0.4, 3.0, wall)                                                 # the east wall: a broken stump along the ramp ...
        f.box(mesh, h - 0.4, h, 3.8, d, 0.4, z1 + 2.9, wall)                                              # ... and standing again over the floor
        f.box(mesh, -h, h, d - 0.7, d, 0.4, z1 + c['ledge'], wall)                                        # the back wall, 1.7 m over the floor: the ledge to the lane
    with mesh.part('wood', False):
        for k in range(7):                                                                                # timbers thrown on the rubble
            u = rng.uniform(-h + 0.5, h - 0.5); v = rng.uniform(ramp_v0 + 0.5, ramp_v1)
            z = 1.0 + (z1 - 1.0) * (v - ramp_v0) / (ramp_v1 - ramp_v0) + 0.25
            p = f.pt(u, v)
            mesh.box((p[0], p[1], z), (rng.uniform(1.6, 3.0), 0.16, 0.16), f.ang + rng.uniform(0, 3.14), tone(P['wood'], rng.uniform(0.5, 0.8)),
                     tilt=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)))
    with mesh.part('stone', False):
        for k in range(5):
            u = rng.uniform(-h + 0.6, h - 0.6); v = rng.uniform(ramp_v0 + 0.3, ramp_v1 - 0.2)
            z = 1.0 + (z1 - 1.0) * (v - ramp_v0) / (ramp_v1 - ramp_v0) + 0.2
            p = f.pt(u, v)
            debris_box(mesh, (p[0], p[1], z), (rng.uniform(0.4, 0.8), rng.uniform(0.3, 0.6), 0.35), f.ang, rng)


def middle_shed_b(mesh, b, rng):
    """The second boat shed after the storm: the east end stands to the roof, the rest is a shell of low walls round a heap of its roof. No wall of the shell is higher than
    a clamber from the heap, and none reaches the roofs: a wall top would be a beam across the gap."""
    f = Frame(b)
    z1 = spec.SHEDROOF_Z
    h = b['w'] / 2
    u = spec.SHED2_FALL
    wall = tone(plaster((0.58, 0.48, 0.40), rng), 0.6)
    rub = tuple(np.array(P['stone']) * 0.66)
    with mesh.part('plaster'):
        f.box(mesh, u, h, 0.0, b['d'], 0.4, z1, wall, tuple(np.array(P['flat']) * 0.6))     # the east end, standing to the roof
        f.box(mesh, -h, u, b['d'] - 0.3, b['d'], 0.4, 2.4, wall)                             # stumps of the back, west and front walls
        f.box(mesh, -h, -h + 0.3, 0.0, b['d'] - 0.3, 0.4, 2.0, wall)
        f.box(mesh, -h + 0.3, u, 0.0, 0.3, 0.4, 1.3, wall)
    with mesh.part('debris'):
        f.box(mesh, -h + 0.3, u, 0.3, b['d'] - 0.3, 0.4, 1.5, rub, tone(P['stone'], 0.62))     # the heap of the fallen roof
    with mesh.part('wood', False):                                                          # its beams, drawn only
        for k in range(5):
            p = f.pt(rng.uniform(-h + 0.8, u - 0.6), rng.uniform(0.8, b['d'] - 0.8))
            mesh.box((p[0], p[1], 1.7), (rng.uniform(1.6, 3.0), 0.16, 0.16), f.ang + rng.uniform(0, 3.14), tone(P['wood'], rng.uniform(0.5, 0.8)),
                     tilt=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)))


def east_shed_b(mesh, b, rng):
    """The east boat shed after the storm: its roof down, a slope of rubble from the quay to the roofs of the sheds beside it."""
    f = Frame(b)
    r = spec.EAST_SHED_RAMP
    z1 = spec.SHEDROOF_Z
    wall = tone(plaster((0.58, 0.48, 0.40), rng), 0.6)
    rub = tuple(np.array(P['stone']) * 0.66)
    h = b['w'] / 2
    u0, u1 = h - (r['u1'] - r['u0']) - 0.4, h - 0.4
    with mesh.part('debris'):
        f.ramp(mesh, u0, u1, r['v0'], r['v1'], 1.0, z1, 0.4, rub, tone(P['stone'], 0.6))                  # the ramp, on the east side of the shed
        f.box(mesh, -h, h, r['v1'], b['d'], 0.4, z1, rub, tone(P['stone'], 0.62))                         # the level of the roofs, where the back of the shed was
    with mesh.part('plaster'):
        f.box(mesh, -h, -h + 0.4, 0.0, 3.2, 0.4, 2.2, wall)                                              # stumps of its walls
        f.box(mesh, u0 - 0.4, u0, 0.0, r['v1'] - 0.8, 0.4, 1.4, wall)
    with mesh.part('wood', False):
        for k in range(6):
            u = rng.uniform(u0 + 0.2, u1 - 0.2); v = rng.uniform(r['v0'] + 0.6, r['v1'])
            z = 1.0 + (z1 - 1.0) * (v - r['v0']) / (r['v1'] - r['v0']) + 0.22
            p = f.pt(u, v)
            mesh.box((p[0], p[1], z), (rng.uniform(1.4, 2.8), 0.14, 0.14), f.ang + rng.uniform(0, 3.14), tone(P['wood'], rng.uniform(0.5, 0.8)),
                     tilt=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)))
