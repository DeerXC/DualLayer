"""Preparing the future (docs/DESIGN.md 3.10, 8.1): the slots and the big things of the stations, as data of the town file (src/scene/Carry.h reads them).

    P1  two planks on the quay in front of the second shed, one raw (pale), one tarred (black); a slot across the roofs of the first two sheds. In A the roof of the
        second shed is whole and the rack of nets shuts the first one off (roofs.net_rack); in B the second has fallen in (ruins.middle_shed_b) and only the tarred
        plank still spans the gap: the way to the net loft and Mira's letter.
    P2  the woman's pot with an olive seed, on a stone step in the shade at the west end of her house; another step in the sun by her door. In the sun the seed is an
        old olive in B (Carry.h draws it from the tree of the ledger): a limb and a crown, climbed to her line and a look over the harbour.
    P3  the lock keeper's box of papers on his table in the hut; a high shelf on its north wall. Both are under the roof; the storm's sea came in to its line on the
        walls (drawn in B), over the table and under the shelf, so only on the shelf does the box keep his diary in B (the thing `lock keeper's diary` comes after it).
A slot is (name, (x, y, z), yaw, the names of its sites (soil, sun, roof, wall, sea: scene/Ledger.h), spans) and a big thing (name, stuff (a name of Ledger.h), colour, (half length, half thickness, half width), home slot), in the plan of the island
(x east, y north, z up; the yaw turns the length of a thing from x toward y); the exporter turns them into the game's.
"""
import math

import numpy as np

from .. import lots, spec
from ..lots import quay_frame
from ..mesh import P
from .blocks import Frame, tone


def plank_ends():
    """(west, east): the ends of the slot of P1, (x, y) on the roofs of the first and the second shed."""
    tag = {b['tag']: b for b in lots.named_buildings() if b.get('tag')}
    p = spec.PLANK
    return Frame(tag['shed1']).pt(*p['west']), Frame(tag['shed2']).pt(*p['east'])


def olive_frame():
    """(at, angle): the point (u, v) of spec.OLIVE in the frame of the roof house by the sea stair, and the angle of its front."""
    t, n, o = quay_frame(spec.OLIVE['x'])
    return (lambda u, v: o + t * u + n * v), math.atan2(t[1], t[0])


def olive_slot(key):
    """(x, y, z) of the top of the step of spec.OLIVE[key] ('shade' or 'sun')."""
    at, _ang = olive_frame()
    p = at(*spec.OLIVE[key])
    return float(p[0]), float(p[1]), spec.QUAY_Z + spec.OLIVE['step'][2]


def olive_steps(mesh):
    """The two stone steps of P2 by the woman's house, in both moments: a step (0.4 m) from the quay."""
    _at, ang = olive_frame()
    su, sv, h = spec.OLIVE['step']
    with mesh.part('stone'):
        for key in ('shade', 'sun'):
            x, y, z = olive_slot(key)
            mesh.box((x, y, spec.QUAY_Z + h / 2), (su, sv, h), ang, tone(P['stone'], 0.85), tone(P['stone'], 0.6))


def hut_frame():
    """(frame, floor): the frame of the lock keeper's hut (blocks.Frame) and the height of its floor."""
    hut = next(b for b in lots.named_buildings() if b['kind'] == 'hut')
    return Frame(hut), hut['pad']


def hut_slot(key):
    """(x, y, z) of the slot of spec.HUT_BOX on his table ('table') or on the high shelf ('shelf')."""
    f, floor = hut_frame()
    H = spec.HUT_BOX
    p = f.pt(*H[key])
    return float(p[0]), float(p[1]), floor + H[key + '_h']


def hut_shelf(mesh, moment):
    """The high shelf on the north wall of the hut, in both moments (it was over the water), and in B the line the storm's sea left on the inner walls."""
    f, floor = hut_frame()
    H = spec.HUT_BOX
    su, sv = H['shelf_size']
    u, _v = H['shelf']
    W = spec.HUT['wall']
    wall = f.d - W                                                                                             # the inner face of the north wall
    top = floor + H['shelf_h']
    wood = tone(P['wood'], 0.7 if moment == 'A' else 0.45)
    with mesh.part('wood', False):
        f.box(mesh, u - su / 2, u + su / 2, wall - sv, wall, top - 0.06, top, wood)                        # the board ...
        for e in (-1, 1):
            f.box(mesh, u + e * (su / 2 - 0.1) - 0.03, u + e * (su / 2 - 0.1) + 0.03, wall - 0.06, wall, top - 0.4, top - 0.06, wood)   # ... on two brackets
    if moment == 'B':
        line = floor + H['tide']
        h = f.w / 2 - W
        d0, d1 = spec.HUT['door']
        band = (0.3, 0.33, 0.32)
        with mesh.part('plaster', False):
            f.box(mesh, -h, h, W, W + 0.02, line - 0.04, line, band)                                       # south
            f.box(mesh, -h, h, wall - 0.02, wall, line - 0.04, line, band)                                 # north
            f.box(mesh, -h, -h + 0.02, W, wall, line - 0.04, line, band)                                   # west
            f.box(mesh, h - 0.02, h, W, d0, line - 0.04, line, band)                                       # east, on both sides of the door
            f.box(mesh, h - 0.02, h, d1, wall, line - 0.04, line, band)


def slots_and_bigs():
    """([slot], [big thing]) of the stations."""
    tag = {b['tag']: b for b in lots.named_buildings() if b.get('tag')}
    p = spec.PLANK
    west, east = plank_ends()
    d = east - west
    mid = 0.5 * (west + east)
    half = (float(np.linalg.norm(d)) / 2, p['thick'] / 2, p['width'] / 2)
    s2 = Frame(tag['shed2'])
    quay = math.atan2(s2.t[1], s2.t[0])
    slots = [('P1 raw plank', (*s2.pt(*p['homes'][0]), spec.QUAY_Z), quay, ('sun', 'sea'), False),
             ('P1 tarred plank', (*s2.pt(*p['homes'][1]), spec.QUAY_Z), quay, ('sun', 'sea'), False),
             ('P1 across the roofs', (*mid, spec.SHEDROOF_Z), math.atan2(d[1], d[0]), ('sun',), True),
             ('P2 in the shade', olive_slot('shade'), olive_frame()[1], ('soil',), False),
             ('P2 on the sunny step', olive_slot('sun'), olive_frame()[1], ('soil', 'sun'), False),
             ('P3 on his table', hut_slot('table'), 0.0, ('roof', 'sea'), False),
             ('P3 on the high shelf', hut_slot('shelf'), 0.0, ('roof',), False)]
    slots = [(n, tuple(float(c) for c in at), float(yaw), sites, spans) for n, at, yaw, sites, spans in slots]
    bigs = [('raw plank', 'raw timber', 'plank', half, 0),
            ('tarred plank', 'tarred timber', 'tar', half, 1),
            ('olive pot', 'olive seed', 'pot', (0.28, 0.3, 0.28), 3),
            ('papers box', 'paper', 'box', spec.HUT_BOX['half'], 5)]
    return slots, bigs


TREE_COLOURS = ('olive', 'leaves')     # the materials Carry.h draws a grown tree in, by name
