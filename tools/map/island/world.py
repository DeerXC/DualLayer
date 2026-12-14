"""The island as a world (the carved ground, the ways, the buildings, the overlooks) and, from it, the things of each moment."""
from dataclasses import dataclass

import numpy as np
from shapely.geometry import Point
from shapely.geometry import box as sbox
from shapely import contains_xy
from shapely.ops import unary_union

from .geo import place, seeded
from . import drawn, finds, land as L, terrain as T, spec, carve, lots, sight, ground, mesh as M
from .parts import boulders, church, cliffs, edges, fair, harbour, houses, landmarks, lighthouse, planting, prepare, procida, q1, q2, q4, roofs, ruins, scenes, terraces, underground


def build_world():
    """(t, blds): the carved ground with its ways, the buildings and the overlooks. The same plan always gives the same world."""
    t = carve.run()
    paved, stairm = ground.way_masks(t)
    t['paved'] = paved; t['stairm'] = stairm; t['lane'] = paved | stairm      # the ground of the ways: a house never changes it
    blds = lots.build(t)
    lots.clear_roofs(t, blds)                                                   # a roof that the ground meets is raised: no tiled roof is a stair (DESIGN 2, principle 3)
    lots.terraces(t, blds)                                                     # the terraces of the houses of the grammar (DESIGN 6.12)
    t['arches'] = lots.arches(t, blds)                                         # the row as one mass over the lanes from the quay (DESIGN 6.12)
    for b in blds:                                                            # a building with a room or an art of its own is cut into the slope, level at its door;
        b['plinth'] = on_plinth(b)                                             # a house of the plan leaves the ground as it is and stands on a plinth (DESIGN 7.13)
        if not b['plinth']:
            T.flatten_poly(t, b['poly'], b['pad'], L.HOUSE_CUT['margin'], L.HOUSE_CUT['reach'], keep=t['lane'])
    carve.fill_beside(t, blds)                         # the slots those cuts left between a way and a wall, filled to the way
    t['footprint'] = contains_xy(unary_union([b['poly'] for b in blds]), T.GX, T.GY)   # the cells under a house: the relief and the beds keep off them
    t['detail'] = T.detail(t, in_art_ground)                                    # the relief under the skeleton's scale, off the ways and houses (DESIGN 7.13)
    lx, ly = spec.LIGHTHOUSE
    pad = Point(lx, ly).buffer(spec.LIGHT['pad_r'])                         # the crag is cut level inside the terrace wall of the tower (spec.LIGHT); the road below it keeps its ground
    before = t['Hc'].copy()
    T.flatten_poly(t, pad, spec.LIGHT['floor'], L.LEVEL['lighthouse_ease'], keep=t['lane'])
    outside = ~contains_xy(pad, T.GX, T.GY)                                  # past the wall the ground is only cut down to the floor, never filled: the wall is the edge
    t['Hc'][:] = np.where(outside, np.minimum(t['Hc'], before), t['Hc'])
    court = spec.HALL_UPPER['stair']                                          # the court before the door of the upper hall, level with its floor
    side = L.LEVEL['court_side']
    T.flatten_poly(t, sbox(court[0] - side, spec.HALL['c'][1] + spec.HALL['d'] / 2, court[0] + side, court[2] - L.LEVEL['court_short']), spec.HALL_UPPER['floor'],
                   L.LEVEL['court_ease'], keep=t['lane'])
    for poly, top in roofs.orchard_footprints():                              # the terraces of the orchard stand on ground cut down under them
        T.flatten_poly(t, poly, top - L.LEVEL['orchard_under'], L.LEVEL['orchard_ease'], keep=t['lane'])
    mouth = next(x for x in t['ways'] if x['id'] == 'caveramp')                 # the landing before the mouth of the cave is level, at the height where the cliff stair meets the cave
    mx, my = mouth['p'][0]
    T.flatten_poly(t, sbox(mx - L.LEVEL['cave_west'], my - L.LEVEL['cave_south'], mx + L.LEVEL['cave_east'], my + L.LEVEL['cave_north']), float(mouth['z'][0]),
                   L.LEVEL['cave_ease'], keep=t['lane'])
    t['hole'] = underground.holes(t) | q4.cellar_holes(t)                                           # what the tunnel and the crypt cut out of the ground
    t['terrace_walls'] = terraces.plan(t, blds)                               # the walls of the terraces on their steps (DESIGN 7.13), and the ground's vertices
    t['slide'] = terraces.slide(t, t['terrace_walls'])                         # pulled into them (ground.triangles)
    t['cliffs'] = cliffs.faces(t, blds)                                         # the cliffs as rock faces of their own, not cells of the drawn ground (DESIGN 7.13)
    t['boulders'] = boulders.places(t, blds, ground.kinds(t))                   # stones fallen at the foot of the rock (DESIGN 7.13)
    sight.place_overlooks(t, blds)
    t['finds'] = finds.placed(t, blds)                                        # the table of finds, each at the height of what holds it (DESIGN 7.10)
    return t, blds


def on_plinth(b):
    """Whether a building stands on a stone plinth that meets the ground as it lies (DESIGN 7.13): a house or shed of the plan. Not the
    buildings built by hand (HERO: rooms the body enters), the church and its tower (the church is a room; both stand on the level square) and the houses drawn by
    a piece of art (spec.ART: the art was modelled on the ground as it was cut). The cut eased the ground to the floor over 1.4 m round a house, which left
    wedges of rock 0.5 to 16 m high at its foot (two thirds of that ring steeper than 35 degrees). An area whose art stands on the plinth (spec.ART `plinth`:
    the plain houses, their walls down to the lowest ground round them) keeps its houses on it."""
    cut = {x for area in spec.ART.values() if not area.get('plinth') for x in area['houses']}
    return b['kind'] in ('house', 'shed') and b.get('tag') not in cut


def wall_faces(blds, plan):
    """The outlines of everything that has a vertical face a thing can hang on: the buildings (their footprints), and each wall and each cheek of the plan of stairs and walls (a thin
    rectangle, 0.3 m thick: its two long faces are faces), the walls of the cellar under the bell stair, and the piece of the cemetery wall that holds the grave candles."""
    from shapely.geometry import Polygon
    out = [b['poly'] for b in blds] + q4.cellar_faces() + [edges.grave_wall_plan()]
    for item in plan:
        if item[0] not in ('wall', 'cheek'):
            continue
        _k, c, size, ang = item[:4]
        L, Wd = size[0], size[1]
        u = np.array([np.cos(ang), np.sin(ang)]); n = np.array([-u[1], u[0]])
        cx, cy = c[0], c[1]
        out.append(Polygon([(cx + u[0] * L / 2 + n[0] * Wd / 2, cy + u[1] * L / 2 + n[1] * Wd / 2), (cx + u[0] * L / 2 - n[0] * Wd / 2, cy + u[1] * L / 2 - n[1] * Wd / 2),
                            (cx - u[0] * L / 2 - n[0] * Wd / 2, cy - u[1] * L / 2 - n[1] * Wd / 2), (cx - u[0] * L / 2 + n[0] * Wd / 2, cy - u[1] * L / 2 + n[1] * Wd / 2)]))
    return out


@dataclass
class Shared:
    """What is the same in both moments and is worked out once."""
    paved: np.ndarray
    stairm: np.ndarray
    plan: list          # stairs and walls (edges.plan_stairs_walls)
    homeless: dict = None   # the props that found no floor under them in a moment (scenes.dress): the checks hold it empty
    room_lamps: dict = None  # the lamps that hang in the rooms in a moment (scenes.room_lamps): the town's lights are read from it
    marks: dict = None      # the named things made in each moment (Mesh.mark): what tools/map/moved.py compares between two builds


def shared(t, blds):
    return Shared(t['paved'], t['stairm'], edges.plan_stairs_walls(t, blds), homeless={'A': [], 'B': []}, room_lamps={'A': [], 'B': []}, marks={'A': [], 'B': []})


RUIN_B = dict(corner=ruins.corner_house_b, shed2=ruins.middle_shed_b, shed3=ruins.east_shed_b)     # spec.FALLEN_B: what each is in B
HERO = ('hall', 'office', 'hut', 'cottage')       # built by hand (landmarks.market_hall, q1.office, q1.hut, q4.cottage)


def art_replaces(key):
    """What the pieces of art replace (spec.ART): the union of one of their lists."""
    return {x for piece in spec.ART.values() for x in piece[key]}


def in_art_ground(points):
    """For each point (n, 2 or 3; x and y are the island's) whether it lies in an area whose ground the art draws (spec.ART ground, DESIGN 7.13)."""
    p = np.asarray(points, float)
    out = np.zeros(len(p), bool)
    for area in spec.ART.values():
        if area['ground']:
            x0, y0, x1, y1 = area['area']
            out |= (p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1)
    return out


def draw_houses(m, t, blds, moment, lit_p):
    """The houses of the plan into m (not the ones built by hand, HERO). Each draws from random generators of its own, seeded by its place (geo.seeded, DESIGN 7.10):
    with 1000 + its index in blds, one fill house fewer gave every house after it a new look."""
    art_houses = art_replaces('houses')
    for b in blds:
        if b['kind'] in HERO:
            continue
        rng = seeded(spec.HOUSE_SEED, 'look', place(b['c']))                  # by the place of the house, not its index in blds: one house fewer re-rolls no other
        rr = seeded(spec.HOUSE_SEED, 'fall', place(b['c'])).random()           # whether it fell in B (houses.house), a stream of its own
        ruin = RUIN_B.get(b.get('tag')) if moment == 'B' else None
        if b.get('tag') in art_houses:                                         # drawn by its art (in both moments): only its solid is kept, as the collider
            with m.collider():
                if ruin:
                    ruin(m, b, rng)
                else:
                    houses.house(m, b, t, moment, rng, lit_p, rr)
        elif ruin:
            ruin(m, b, rng)
        else:
            houses.house(m, b, t, moment, rng, lit_p, rr)


def objects(t, blds, moment, sh, art=None):
    """The things standing on the ground in one moment, as arrays (Mesh.arrays). Each part has its own seeded generator, so a change to one leaves the rest as it was.
    `art`: the triangles (n, 3, 3) that the pieces of art draw in this moment (the town build has them): what hangs on a wall is put on the face that is drawn
    (drawn.Faces), the art's where it replaces a house. Without it only the generator's own faces are asked."""
    H = t['Hc']
    m = M.Mesh()
    lit_p = 0.10 if moment == 'A' else 0.17
    tagged = {b['tag']: b for b in blds if b.get('tag')}
    art_arches = art_replaces('arches')
    draw_houses(m, t, blds, moment, lit_p)
    for a in t['arches']:                                                     # the row as one mass over its lanes; what leant on a house that fell in B is gone with it
        if moment == 'A' or a['b']:
            if a.get('way') in art_arches:
                with m.collider():
                    procida.lane_arch(m, a)
            else:
                procida.lane_arch(m, a)
    q2.portal_static(m, t, moment)
    if 'porch' in art_replaces('pieces'):
        with m.collider():
            church.porch(m, moment)
    else:
        church.porch(m, moment)
    if 'belfry' in art_replaces('pieces'):
        with m.collider():
            church.church_static(m, t, blds, moment)
    else:
        church.church_static(m, t, blds, moment)
    underground.tunnel(m, t, moment)
    if 'crypt' in art_replaces('pieces'):
        with m.collider():
            underground.crypt(m, t, moment)
    else:
        underground.crypt(m, t, moment)
    shed = tagged['shed1']
    if 'loft' in art_replaces('pieces'):
        with m.collider():
            roofs.loft(m, shed, moment)
    else:
        roofs.loft(m, shed, moment)
    roofs.net_poles(m, shed, moment, np.random.default_rng(32))
    prepare.olive_steps(m)
    if 'orchard' in art_replaces('pieces'):
        with m.collider():
            roofs.orchard(m, np.random.default_rng(32))
    else:
        roofs.orchard(m, np.random.default_rng(32))
    if moment == 'A':
        roofs.crate_ladder(m, tagged['shed2'], np.random.default_rng(33))
        roofs.net_rack(m, shed, np.random.default_rng(33))
    if 'office' in art_replaces('pieces'):
        with m.collider():
            q1.office(m, moment, np.random.default_rng(5))
    else:
        q1.office(m, moment, np.random.default_rng(5))
    if 'hut' in art_replaces('pieces'):
        with m.collider():
            q1.hut(m, moment, np.random.default_rng(6))
            prepare.hut_shelf(m, moment)
    else:
        q1.hut(m, moment, np.random.default_rng(6))
        prepare.hut_shelf(m, moment)
    q1.hut_and_winch(m)
    if moment == 'B':
        if 'heap' in art_replaces('pieces'):
            with m.collider():
                q1.heap(m)
        else:
            q1.heap(m)
    else:
        fair.fair_things(m, H, art_stalls='stalls' in art_replaces('pieces'))
    if 'hall' in art_replaces('pieces'):
        with m.collider():
            landmarks.market_hall(m, np.random.default_rng(4), t, moment)
    else:
        landmarks.market_hall(m, np.random.default_rng(4), t, moment)
    if 'lighthouse' in art_replaces('pieces'):
        with m.collider():
            lighthouse.shell(m, moment); lighthouse.helix_stair(m); lighthouse.lamp_room(m, moment)
    else:
        lighthouse.shell(m, moment); lighthouse.helix_stair(m); lighthouse.lamp_room(m, moment)
    if 'cottage' in art_replaces('pieces'):
        with m.collider():
            q4.cottage(m, moment)
    else:
        q4.cottage(m, moment)
    if 'cellar' in art_replaces('pieces'):
        with m.collider():
            q4.cellar(m, moment)
    else:
        q4.cellar(m, moment)
    harbour.pier_and_harbour(m, moment, skip_bollards=art_replaces('bollards'))
    if 'gate' in art_replaces('pieces'):
        with m.collider():
            harbour.sea_gate(m)
    else:
        harbour.sea_gate(m)
    harbour.boats(m, moment)
    harbour.quay_stone(m, np.random.default_rng(40))
    harbour.lamps(m, moment, skip=art_replaces('lamps'))
    planting.trees(m, t, 14, blds)
    planting.olives(m, t, 17, blds)
    edges.cemetery(m, H, np.random.default_rng(15), t)
    edges.emit_stairs_walls(m, sh.plan, H, skip=art_replaces('flights'))
    terraces.terrace_walls(m, t['terrace_walls'])
    boulders.boulder_meshes(m, t['boulders'])
    cliffs.rock_faces(m, t['cliffs'])                                          # colliders: the town draws them as the ground, the rocks set into them are parts/beds.py's
    edges.emit(m, t, moment, art=art_replaces('pieces'))
    edges.benches(m, t)
    edges.shed_extras(m)
    edges.north_landing(m)
    edges.caves(m)
    idx = m.floor_index()                                                     # what has been built is what a prop can stand on
    def ground(x, y, zh, below=spec.FIND_REACH, above=spec.FIND_REACH):
        """The floor under a prop: where the table puts it, or the nearest within 1.6 m of it (a prop is moved to a floor, never left in the air), at the height of what holds it
        (finds.settle) within spec.FIND_REACH (`below` and `above`: another window). Returns (x, y, z) or None."""
        for r in (0.0, 0.4, 0.8, 1.2, 1.6):
            for ang in (np.linspace(0.0, 2 * np.pi, 8, endpoint=False) if r else (0.0,)):
                px, py = x + r * np.cos(ang), y + r * np.sin(ang)
                s = M.Mesh.floor_under(idx, px, py, zh, below=below, above=above)
                iy_, ix_ = T.cell(px, py)
                g = T.height_at(H, px, py) if 0 <= ix_ < T.NX and 0 <= iy_ < T.NY and t['land'][iy_, ix_] else None   # the drawn ground there, not the height of its cell (at a terrace's edge they part by metres)
                if g is not None and zh - below <= g <= zh + above and (s is None or g > s):
                    s = g
                if s is not None:
                    return px, py, s
        return None
    walls = wall_faces(blds, sh.plan)                                           # the faces that a prop may hang on or span between: the buildings, the walls that hold the roads and the cheeks of the stairs
    seen = np.asarray(m.V, float).reshape(-1, 3, 3)[np.asarray(m.X) != M.COLLIDER]      # what is drawn so far: a collider is no wall to hang on
    faces = drawn.Faces(seen if art is None else np.concatenate([seen, art]))
    sh.homeless[moment] = scenes.dress(m, t['finds'], moment, ground, walls, faces=faces)
    if moment == 'A':
        sh.homeless[moment] += fair.hung(m, faces, ground)                    # the fair's bunting and bulbs, on what is drawn
    sh.room_lamps[moment], none = scenes.room_lamps(m, t['finds'], faces, moment)
    sh.homeless[moment] += [n for n in none if moment == 'A']                # (in B a room may have lost its ceiling, and its lamp with it)
    sh.marks[moment] = m.marks
    return m.arrays()
