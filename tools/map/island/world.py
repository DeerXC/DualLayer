"""The island as a world (the carved ground, the ways, the buildings, the overlooks) and, from it, the things of each moment."""
from dataclasses import dataclass

import numpy as np
from shapely.geometry import Point

from . import terrain as T, spec, carve, lots, sight, ground, mesh as M
from .parts import edges, fair, harbour, houses, landmarks, planting, q1


def build_world():
    """(t, blds): the carved ground with its ways, the buildings and the overlooks. The same plan always gives the same world."""
    t = carve.run()
    paved, stairm = ground.way_masks(t)
    t['paved'] = paved; t['stairm'] = stairm; t['lane'] = paved | stairm      # the ground of the ways: a house never changes it
    blds = lots.build(t)
    for b in blds:                                                            # each house is cut into the slope, level at its door
        T.flatten_poly(t, b['poly'], b['pad'], 1.4, 2.5, keep=t['lane'])
    lx, ly = spec.LIGHTHOUSE
    T.flatten_poly(t, Point(lx, ly).buffer(spec.LIGHTHOUSE_FOOT_R), T.height_at(t['Hc'], lx, ly), 2.0)
    sight.place_overlooks(t, blds)
    return t, blds


@dataclass
class Shared:
    """What is the same in both moments and is worked out once."""
    paved: np.ndarray
    stairm: np.ndarray
    plan: list          # stairs and walls (edges.plan_stairs_walls)


def shared(t, blds):
    return Shared(t['paved'], t['stairm'], edges.plan_stairs_walls(t, blds))


HERO = ('hall', 'office')       # built by hand (landmarks.market_hall, q1.office)


def objects(t, blds, moment, sh):
    """The things standing on the ground in one moment, as arrays (Mesh.arrays). Each part has its own seeded generator, so a change to one leaves the rest as it was."""
    H = t['Hc']
    m = M.Mesh()
    lit_p = 0.10 if moment == 'A' else 0.17
    for i, b in enumerate(blds):
        if b['kind'] not in HERO:
            houses.house(m, b, t, moment, np.random.default_rng(1000 + i), lit_p, np.random.default_rng(9000 + i).random())
    q1.office(m, moment, np.random.default_rng(5))
    q1.hut_and_winch(m)
    if moment == 'B':
        q1.heap(m)
    else:
        fair.fair_things(m, H)
    landmarks.market_hall(m, np.random.default_rng(4))
    landmarks.lighthouse(m, H)
    harbour.pier_and_harbour(m, moment)
    harbour.boats(m, moment)
    harbour.lamps(m, moment)
    planting.trees(m, t, np.random.default_rng(14), blds)
    planting.olives(m, t, np.random.default_rng(17), blds)
    edges.cemetery(m, H, np.random.default_rng(15), t)
    edges.emit_stairs_walls(m, sh.plan)
    edges.emit(m, t, moment)
    edges.benches(m, t)
    edges.shed_extras(m)
    edges.north_landing(m)
    edges.caves(m)
    return m.arrays()
