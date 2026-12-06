"""The harbour round the first question: the pier (its end gone in B), the bollards, the slipway and its crane, the mole, the piers of the sea gate, the boats, the lamps of the quay.
"""
import math
import numpy as np

from .. import terrain as T, spec
from ..geo import spline
from ..mesh import P

yf = T.quay_face

STONE_B = tuple(np.array(P['stone']) * 0.9)


def pier_and_harbour(mesh, moment):
    """The pier (its end is gone in B), bollards, the slipway and the crane, the mole and the piers of the sea gate (the gate itself is a thing of Q1)."""
    x0 = spec.PIER_X
    yface = yf(x0)
    L = spec.PIER_LEN if moment == 'A' else spec.PIER_LEN - spec.PIER_GAP
    with mesh.part('wood'):
        mesh.box((x0, yface - L / 2 - 0.2, 0.94), (2.4, L, 0.12), 0, P['wood'])                       # the deck is one slab, its top the level of the quay
    with mesh.part('wood', False):
        for k in range(int(L / 0.45)):                                                                   # the joints of the planks
            y = yface - k * 0.45 - 0.2
            mesh.quad((x0 - 1.2, y, 1.003), (x0 + 1.2, y, 1.003), (x0 + 1.2, y - 0.04, 1.003), (x0 - 1.2, y - 0.04, 1.003), tuple(np.array(P['wood']) * 0.6))
        for k in range(0, int(L / 3.0) + 1):
            for sx in (-1.1, 1.1):
                mesh.box((x0 + sx, yface - k * 3.0, -0.3), (0.28, 0.28, 2.4), 0, P['dark'])
        if moment == 'B':      # the broken end: two stumps and a plank hanging
            mesh.box((x0 + 0.9, yface - L - 0.5, 0.3), (0.28, 0.28, 1.4), 0, P['dark'], tilt=(0.0, 0.3))
            mesh.box((x0 - 0.8, yface - L - 1.6, 0.1), (0.28, 0.28, 1.2), 0, P['dark'], tilt=(0.0, -0.2))
            mesh.box((x0, yface - L + 0.2, 0.7), (2.0, 0.6, 0.1), 0, P['wood'], tilt=(0.0, 0.5))
    with mesh.part('iron', False):
        for x in np.arange(-20, 44, 6.5):      # bollards along the quay
            mesh.cyl((x, yf(x) + 0.7), 0.22, 0.2, 1.0, 1.55, P['dark'], n=8, capcol=(0.3, 0.3, 0.32))
        cx = 38.4; cyy = yf(41.5) + 1.4      # the crane
        mesh.box((cx, cyy, 3.0), (0.45, 0.45, 4.0), 0, P['dark'])
        mesh.box((cx + 1.2, cyy, 5.0), (3.2, 0.3, 0.3), 0, P['dark'])
        mesh.box((cx + 2.7, cyy, 4.1), (0.06, 0.06, 1.8), 0, (0.3, 0.25, 0.2))
    with mesh.part('stone'):
        xs = [40.0, 43.4]      # the slipway: a ramp down into the water
        ya = yf(41.5)
        mesh.quad((xs[0], ya + 0.2, 1.0), (xs[1], ya + 0.2, 1.0), (xs[1], ya - 9.0, -1.6), (xs[0], ya - 9.0, -1.6), tuple(np.array(P['quay']) * 0.85), 0, 0.8)
        mol = spline(spec.MOLE, 60)      # the mole
        top, foot, wall = spec.MOLE_TOP, spec.MOLE_FOOT, spec.MOLE_WALL
        for i in range(len(mol) - 1):
            a, b = mol[i], mol[i + 1]
            d = b - a; Ln = np.hypot(*d); ang = math.atan2(d[1], d[0])
            m = (a + b) / 2
            mesh.box((m[0], m[1], (top + foot) / 2), (Ln + 0.1, spec.MOLE_WIDTH, top - foot), ang, STONE_B, tuple(np.array(P['pave']) * 0.95))
            if (i + wall['phase']) % wall['every'] >= wall['run']:
                continue      # a gap in the parapet: the sea is seen through it
            nrm = np.array([d[1], -d[0]]) / Ln      # parapet on the sea side
            if nrm[1] < 0:
                nrm = -nrm
            off = spec.MOLE_WIDTH / 2 - wall['thick'] / 2 - 0.05
            mesh.box((m[0] - nrm[0] * off, m[1] - nrm[1] * off, top + wall['height'] / 2), (Ln + 0.1, wall['thick'], wall['height']), ang, STONE_B)
        mesh.cyl((mol[0][0], mol[0][1]), 1.3, 1.1, top, 5.5, STONE_B, n=10)
        gx = spec.SEA_GATE_X      # the two stone piers of the sea gate with the arch between them
        for gy_ in spec.GATE_Y:
            mesh.box((gx, gy_, 2.2), (2.4, 2.4, 6.4), 0, STONE_B)
            mesh.box((gx, gy_, 5.6), (2.8, 2.8, 0.4), 0, tuple(np.array(STONE_B) * 0.9))
        mesh.box((gx, sum(spec.GATE_Y) / 2, 6.0), (2.4, spec.GATE_Y[1] - spec.GATE_Y[0], 1.0), 0, STONE_B)
    with mesh.part('roof'):
        mesh.cone((mol[0][0], mol[0][1]), 1.6, 5.5, 7.2, P['slate'], n=10)


BOAT_SPOTS = [(-14, -33.0, 0.15), (-5, -35.0, -0.1), (2, -36.5, 0.3), (21, -34.5, 0.1), (29, -37.0, -0.25),
              (13, -39.0, 0.12), (35.5, -34.5, 0.0), (-8, -39.0, 0.3), (25, -39.8, -0.1)]


BOAT_COLOURS = [(0.78, 0.30, 0.22), (0.22, 0.42, 0.58), (0.88, 0.82, 0.68), (0.30, 0.50, 0.36), (0.9, 0.7, 0.2)]


def boats(mesh, moment):
    """A: boats moored in the basin (drawn, not stood on). B: three wrecks."""
    with mesh.part('wood', False):
        for k, (x, y, a) in enumerate(BOAT_SPOTS[:len(BOAT_SPOTS) if moment == 'A' else 3]):
            c = BOAT_COLOURS[k % len(BOAT_COLOURS)]
            if moment == 'B':
                c = tuple(np.array(c) * 0.4)
                mesh.box((x, y, -0.5), (5.0, 1.8, 0.9), a, c, tilt=(0.0, 0.45))
                mesh.box((x + 1.0, y, 0.4), (0.12, 0.12, 2.6), a, P['dark'], tilt=(0.5, 0.0))
                continue
            mesh.box((x, y, 0.05), (5.0, 1.8, 0.9), a, c, (0.82, 0.74, 0.58))
            mesh.box((x + math.cos(a) * 2.5, y + math.sin(a) * 2.5, 0.25), (0.8, 1.0, 0.7), a, c)
            mesh.box((x, y, 2.0), (0.1, 0.1, 3.4), 0, (0.4, 0.3, 0.22))
            mesh.box((x, y, 0.5), (1.5, 1.0, 0.1), a, (0.9, 0.9, 0.8))


def lamps(mesh, moment):
    for x in np.arange(-18, 44, 11):
        y = yf(x) + 3.0
        with mesh.part('iron', False):
            mesh.box((x, y, 2.6), (0.12, 0.12, 3.2), 0, P['dark'])
        mesh.box((x, y, 4.3), (0.35, 0.35, 0.5), 0, (1.0, 0.8, 0.45), e=1.0 if moment == 'A' else 0.6)
