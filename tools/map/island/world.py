"""The island as a world (the carved ground, the ways, the buildings, the overlooks) and, from it, the things of each moment."""
from dataclasses import dataclass

import numpy as np
from shapely.geometry import Point
from shapely.geometry import box as sbox

from . import finds, terrain as T, spec, carve, lots, sight, ground, mesh as M
from .parts import church, edges, fair, harbour, houses, landmarks, lighthouse, planting, q1, q2, q4, roofs, ruins, scenes, underground


def build_world():
    """(t, blds): the carved ground with its ways, the buildings and the overlooks. The same plan always gives the same world."""
    t = carve.run()
    paved, stairm = ground.way_masks(t)
    t['paved'] = paved; t['stairm'] = stairm; t['lane'] = paved | stairm      # the ground of the ways: a house never changes it
    blds = lots.build(t)
    for b in blds:                                                            # each house is cut into the slope, level at its door
        T.flatten_poly(t, b['poly'], b['pad'], 1.4, 2.5, keep=t['lane'])
    lx, ly = spec.LIGHTHOUSE
    T.flatten_poly(t, Point(lx, ly).buffer(spec.LIGHT['pad_r']), spec.LIGHT['floor'], 2.0)        # the crag is cut level at the door of the tower
    court = spec.HALL_UPPER['stair']                                          # the court before the door of the upper hall, level with its floor
    T.flatten_poly(t, sbox(court[0] - 1.6, spec.HALL['c'][1] + spec.HALL['d'] / 2, court[0] + 1.6, court[2] - 0.3), spec.HALL_UPPER['floor'], 0.8, keep=t['lane'])
    for poly, top in roofs.orchard_footprints():                              # the terraces of the orchard stand on ground cut down under them
        T.flatten_poly(t, poly, top - 1.2, 0.5, keep=t['lane'])
    mouth = next(x for x in t['ways'] if x['id'] == 'caveramp')                 # the landing before the mouth of the cave is level, at the height where the cliff stair meets the cave
    T.flatten_poly(t, sbox(mouth['p'][0][0] - 2.4, mouth['p'][0][1] - 3.0, mouth['p'][0][0] + 1.6, mouth['p'][0][1] + 0.1), float(mouth['z'][0]), 0.6, keep=t['lane'])
    t['hole'] = underground.holes(t) | q4.cellar_holes(t)                                           # what the tunnel and the crypt cut out of the ground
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


HERO = ('hall', 'office', 'cottage')       # built by hand (landmarks.market_hall, q1.office, q4.cottage)


def objects(t, blds, moment, sh):
    """The things standing on the ground in one moment, as arrays (Mesh.arrays). Each part has its own seeded generator, so a change to one leaves the rest as it was."""
    H = t['Hc']
    m = M.Mesh()
    lit_p = 0.10 if moment == 'A' else 0.17
    tagged = {b['tag']: b for b in blds if b.get('tag')}
    for i, b in enumerate(blds):
        if b['kind'] in HERO:
            continue
        rng = np.random.default_rng(1000 + i)
        if moment == 'B' and b.get('tag') == 'corner':
            ruins.corner_house_b(m, b, rng)
        elif moment == 'B' and b.get('tag') == 'shed3':
            ruins.east_shed_b(m, b, rng)
        elif b['kind'] == 'hut':
            q1.hut_room(m, b, moment, rng)
        else:
            houses.house(m, b, t, moment, rng, lit_p, np.random.default_rng(9000 + i).random())
    scenes.dress(m, finds.all_finds(), moment)
    q2.portal_static(m, t, moment)
    church.church_static(m, t, blds, moment)
    underground.tunnel(m, t, moment)
    underground.crypt(m, t, moment)
    shed = tagged['shed1']
    roofs.loft(m, shed, moment, np.random.default_rng(31))
    roofs.orchard(m, np.random.default_rng(32))
    if moment == 'A':
        roofs.crate_ladder(m, shed, np.random.default_rng(33))
        roofs.raft(m, np.random.default_rng(34))
    q1.office(m, moment, np.random.default_rng(5))
    q1.hut_and_winch(m)
    if moment == 'B':
        q1.heap(m)
    else:
        fair.fair_things(m, H)
    landmarks.market_hall(m, np.random.default_rng(4), t)
    lighthouse.shell(m, moment); lighthouse.helix_stair(m); lighthouse.lamp_room(m, moment)
    q4.static(m, t, blds, moment)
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
