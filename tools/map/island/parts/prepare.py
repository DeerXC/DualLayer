"""Preparing the future (docs/DESIGN.md 3.10, 8.1): the slots and the big things of the stations, as data of the town file (src/scene/Carry.h reads them).

    P1  two planks on the quay in front of the second shed, one raw (pale), one tarred (black); a slot across the roofs of the first two sheds. In A the roof of the
        second shed is whole and the rack of nets shuts the first one off (roofs.net_rack); in B the second has fallen in (ruins.middle_shed_b) and only the tarred
        plank still spans the gap: the way to the net loft and Mira's letter.
A slot is (name, (x, y, z), yaw, the names of its sites (soil, sun, roof, wall, sea: scene/Ledger.h), spans) and a big thing (name, stuff (a name of Ledger.h), colour, (half length, half thickness, half width), home slot), in the plan of the island
(x east, y north, z up; the yaw turns the length of a thing from x toward y); the exporter turns them into the game's.
"""
import math

import numpy as np

from .. import lots, spec
from .blocks import Frame


def plank_ends():
    """(west, east): the ends of the slot of P1, (x, y) on the roofs of the first and the second shed."""
    tag = {b['tag']: b for b in lots.named_buildings() if b.get('tag')}
    p = spec.PLANK
    return Frame(tag['shed1']).pt(*p['west']), Frame(tag['shed2']).pt(*p['east'])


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
             ('P1 across the roofs', (*mid, spec.SHEDROOF_Z), math.atan2(d[1], d[0]), ('sun',), True)]
    slots = [(n, tuple(float(c) for c in at), float(yaw), sites, spans) for n, at, yaw, sites, spans in slots]
    bigs = [('raw plank', 'raw timber', 'plank', half, 0),
            ('tarred plank', 'tarred timber', 'tar', half, 1)]
    return slots, bigs
