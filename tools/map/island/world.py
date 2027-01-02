"""The island as a world (the carved ground, the ways, the buildings, the overlooks) and, from it, the things standing on it."""
import math
from dataclasses import dataclass

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as sbox
from shapely import contains_xy
from shapely.ops import unary_union

from .geo import place, seeded
from . import drawn, finds, form, land as L, terrain as T, spec, carve, lots, sight, ground, mesh as M
from .parts import aerial, beacon, boulders, chalk, church, clearance, cliffs, cutwalls, edges, fair, favours, fish_shop, flights, floors, harbour, headland, home, houses, landmarks, lighthouse, lintel, planting, procida, sculpted, roofs, scenes, sea_watch, seagate, setback, streetside, terraces, trades, tubs, underpin
from .solids import beacon as solid_beacon
from .solids.rooms import entered_rooms


def build_world():
    """(t, blds): the carved ground with its ways, the buildings, the overlooks and the plants. The same plan always gives the same world."""
    t = carve.run()
    paved, stairm = ground.way_masks(t)
    t['paved'] = paved; t['stairm'] = stairm; t['lane'] = paved | stairm      # the ground of the ways: a house never changes it,
    t['kept'] = t['lane'] | t['flights']                                       # nor the ground cut level beside a stair
    blds = lots.build(t)
    lots.clear_roofs(t, blds)                                                   # a roof that the ground meets is raised: no tiled roof is a stair (DESIGN 2, principle 3)
    lots.terraces(t, blds)                                                     # the terraces of the houses of the grammar (DESIGN 6.12)
    t['arches'] = lots.arches(t, blds)                                         # the row as one mass over the lanes from the quay (DESIGN 6.12)
    for b in blds:                                                            # a building with a room or an art of its own is cut into the slope, level at its door;
        b['plinth'] = on_plinth(b)                                             # a house of the plan leaves the ground as it is and stands on a plinth (DESIGN 7.13)
        if not b['plinth']:
            keep = t['kept']
            if b['kind'] == 'church':                                         # the way into the nave is laid on its floor: the ground under it is cut as the rest of the church's
                keep = keep & ~contains_xy(b['poly'], T.GX, T.GY)
            T.flatten_poly(t, b['poly'], b['pad'], L.HOUSE_CUT['margin'], L.HOUSE_CUT['reach'], keep=keep)
    clear_fronts(t, blds)                              # no hill in the doorways
    clear_cottage(t)
    form.hold_courts(t)                                # level again where the shoulders of the ways cut into them
    carve.fill_beside(t, blds)                         # the slots those cuts left between a way and a wall, filled to the way
    carve.fill_behind(t, blds)                         # the slots between the back wall of a building and the bank behind it
    t['footprint'] = contains_xy(unary_union([b['poly'] for b in blds]), T.GX, T.GY)   # the cells under a house: the relief and the beds keep off them
    t['detail'] = T.detail(t, in_art_ground)                                    # the relief under the skeleton's scale, off the ways and houses (DESIGN 7.13)
    # the crag is cut level for the court before the lighthouse's door (spec.BEACON) and for the ground room; the road below it keeps its ground
    pad = unary_union([Polygon(solid_beacon.court_plan()).difference(sbox(*L.LEVEL['court_wall'])), Point(*spec.LIGHTHOUSE).buffer(spec.LIGHT['r0'] - 0.5 * spec.LIGHT['wall'])])
    before = t['Hc'].copy()
    T.flatten_poly(t, pad, spec.LIGHT['floor'], L.LEVEL['lighthouse_ease'], keep=t['kept'])
    outside = ~contains_xy(pad, T.GX, T.GY)                                  # past the wall the ground is only cut down to the floor, never filled: the wall is the edge
    t['Hc'][:] = np.where(outside, np.minimum(t['Hc'], before), t['Hc'])
    under_the_shaft(t)
    t['paved'] |= contains_xy(Polygon(solid_beacon.court_plan()), T.GX, T.GY)      # laid with flags (parts/floors.py)
    court = spec.HALL_UPPER['stair']                                          # the court before the door of the upper hall, level with its floor
    side = L.LEVEL['court_side']
    T.flatten_poly(t, sbox(court[0] - side, spec.HALL['c'][1] + spec.HALL['d'] / 2, court[0] + side, court[2] - L.LEVEL['court_short']), spec.HALL_UPPER['floor'],
                   L.LEVEL['court_ease'], keep=t['kept'])
    for poly, top in roofs.orchard_footprints():                              # the terraces of the orchard stand on ground cut down under them
        T.flatten_poly(t, poly, top - L.LEVEL['orchard_under'], L.LEVEL['orchard_ease'], keep=t['kept'])
    T.flatten_poly(t, sbox(*L.LEVEL['stall_front']), spec.SQUARE_Z, L.LEVEL['stall_ease'], keep=t['kept'])      # the square, to the wall of the stall house
    T.flatten_poly(t, sbox(*L.LEVEL['hut_front']), spec.QUAY_Z, L.LEVEL['hut_ease'], keep=t['kept'])             # the quay, to the door of the lock keeper's hut
    lookout_shelves(t)
    stair_shelf(t)
    carve.fill_hollows(t)                                                     # the hollow between the road of the lighthouse and its court
    t['hole'] = headland.cellar_holes(t)                                      # what the cellar under the mound cuts out of the ground
    t['cut_walls'] = cutwalls.hold(t)                                         # the walls that hold the banks beside the ways, the ground fitted to them (DESIGN 7.13)
    setback.cut_back(t, blds)                                                 # room for the rock where a cliff stands close to a way (DESIGN 7.13)
    t['terrace_walls'] = terraces.plan(t, blds)                               # the walls of the terraces on their steps (DESIGN 7.13), and the ground's vertices
    terraces.ease(t, t['terrace_walls'])                                      # a step goes on as a slope past the end of its wall
    t['slide'] = carve.way_slide(t, terraces.slide(t, t['terrace_walls'] + t['cut_walls']))         # pulled into them, and to the edges of the ways (ground.triangles)
    T.cut_terraces(t)
    t['floors'] = floors.lay_floors(t, blds)                                     # the flags and the grass of the courts (land.COURT_FLOORS)
    t['cliffs'] = cliffs.faces(t, blds)                                         # the cliffs as rock faces of their own, not cells of the drawn ground (DESIGN 7.13)
    sight.place_overlooks(t, blds)
    t['finds'] = finds.placed(t, blds)                                        # the table of finds, each at the height of what holds it (DESIGN 7.10)
    room = clearance.Clearance(t, blds)
    t['rock'] = sculpted.rock_of(t['Hc'])                                                  # the rock over the steep ground, clear of the finds (DESIGN 7.13)
    t['boulders'] = boulders.places(t, ground.kinds(t), room.everywhere())          # stones fallen at the foot of the rock (DESIGN 7.13), none in what the lighthouse takes
    t['boulders'] = [b for b in t['boulders'] if beacon.taken().distance(Point(b[:2])) > b[3]]
    t['boulders'] = sculpted.stones_beside(t['boulders'], t['rock'])
    t['scree'] = [b for b in sculpted.stones_beside(boulders.scree(t, ground.kinds(t)), t['rock']) if beacon.taken().distance(Point(b[:2])) > b[3]]
    t['plants'] = planting.grow(t, blds)                                      # what grows in the room that is left (DESIGN 6.13)
    return t, blds


def under_the_shaft(t):
    """The crag cut down round the lighthouse where the court is not: against the bare shaft in the north and west, and to the floors of the arches of its stair (solids/beacon.py ground_top).
    Cut, and filled only to the ledge under the piers; the ways keep their ground. Inside the wall it is the floor of the ground room."""
    B = spec.BEACON
    dx, dy = T.GX - spec.LIGHTHOUSE[0], T.GY - spec.LIGHTHOUSE[1]
    turn = np.degrees(np.arctan2(dy, dx)) % 360.0
    r = np.hypot(dx, dy)
    room = r <= spec.LIGHT['r0'] - spec.LIGHT['wall'] - 0.1
    t['Hc'][room] = np.minimum(t['Hc'][room], spec.LIGHT['floor'])
    near = ~room & (r <= B['reach']) & (turn > B['skirt'][0][0]) & (turn < B['stair']['top'] - 2.0) & ~t['kept']
    j, i = np.nonzero(near)
    t['Hc'][j, i] = np.minimum(t['Hc'][j, i], [solid_beacon.ground_top(d) for d in turn[j, i]])
    ledge = np.array(B['ledge'])                                                    # and filled to the ledge that bears the piers over the road
    on = (turn > ledge[0, 0]) & (turn < ledge[-1, 0]) & (r <= np.interp(turn, ledge[:, 0], ledge[:, 1])) & ~t['lane']
    t['Hc'][on] = np.maximum(t['Hc'][on], spec.LIGHT['floor'] + np.interp(turn[on], ledge[:, 0], ledge[:, 2]))


def clear_fronts(t, blds):
    """The ground under a house on a plinth cut down to its floor (land.UNDER_HOUSE): the house leaves the slope as it is, also inside its walls, and
    where the door stands back in the wall the slope came through it. The ground keeps its height
    within `rim` m of the other walls, where it meets the slope outside."""
    H = t['Hc']
    for b in blds:
        if not b['plinth']:
            continue
        win = T.window(b['poly'].buffer(L.UNDER_HOUSE['sill']).bounds)
        dx, dy = T.GX[win] - b['c'][0], T.GY[win] - b['c'][1]
        behind = b['d'] / 2 - (dx * b['front'][0] + dy * b['front'][1])
        inner = contains_xy(b['poly'].buffer(-L.UNDER_HOUSE['rim']), T.GX[win], T.GY[win])
        sel = contains_xy(b['poly'], T.GX[win], T.GY[win]) & (inner | (behind < L.UNDER_HOUSE['front'])) & ~t['kept'][win]
        sill = contains_xy(b['poly'].buffer(L.UNDER_HOUSE['sill']), T.GX[win], T.GY[win]) & (behind <= 0) & (H[win] < b['pad'] + L.UNDER_HOUSE['hump'])
        H[win] = np.where(sel | (sill & ~t['kept'][win]), np.minimum(H[win], b['pad']), H[win])


def clear_cottage(t):
    """The ground under the keeper's cottage a hand under its floor: the end of its path lies at the height of the floor and came up between the boards inside the door."""
    r = next(r for r in entered_rooms() if r.name == 'cottage')
    under = (T.GX > r.x0 - 0.3) & (T.GX < r.x1 + 0.3) & (T.GY > r.y0 - 0.3) & (T.GY < r.y1 + 0.3)
    t['Hc'][under] = np.minimum(t['Hc'][under], r.floor - 0.1)


def lookout_shelves(t):
    """A level shelf for the bench of each lookout of land.LOOKOUT, at the height of the nearest way. The shelf belongs to the ground of the ways from then on: no rock,
    boulder or plant stands on it."""
    K = L.LOOKOUT
    long, deep = K['size'][0] / 2, K['size'][1] / 2
    faces = {o['id']: o['face'] for o in spec.OVERLOOKS}
    for id_, at in K['at'].items():
        view = np.array(faces[id_], float) / np.linalg.norm(faces[id_])
        side = np.array([-view[1], view[0]])
        shelf = Polygon([at + side * a * long + view * b * deep for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        z = min((np.hypot(*(w['p'] - at).T).min(), w['z'][np.hypot(*(w['p'] - at).T).argmin()]) for w in t['ways'])[1]
        T.flatten_poly(t, shelf, float(z), K['ease'], keep=t['kept'])
        t['lane'] |= contains_xy(shelf, T.GX, T.GY)


def stair_shelf(t):
    """The level shelf beside the keeper's stair on which the father's bench stands (land.STAIR_SEAT), at the height of the tread beside it: no wall of the stair crosses it (parts/edges.py)."""
    shelf, w = edges.seat_shelf(), next(w for w in t['ways'] if w['id'] == L.STAIR_SEAT['way'])
    z = w['z'][np.hypot(*(w['p'] - L.STAIR_SEAT['at']).T).argmin()]
    T.flatten_poly(t, shelf, float(z), L.STAIR_SEAT['ease'], keep=t['kept'])
    t['lane'] |= contains_xy(shelf, T.GX, T.GY)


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
    out = [b['poly'] for b in blds] + headland.cellar_faces() + [edges.grave_wall_plan()]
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
    """What is worked out once, before the things are built, and what building them leaves for the town file and the checks."""
    paved: np.ndarray
    stairm: np.ndarray
    plan: list          # stairs and walls (edges.plan_stairs_walls)
    homeless: list = None    # the props that found no floor under them (scenes.dress): the checks hold it empty
    room_lamps: list = None  # the lamps that hang in the rooms (scenes.room_lamps): the town's lights are read from it
    street_lamps: list = None  # the lanterns on the walls of the lanes (parts/streetside.py): (x, y, z, the nights each is dark)
    herbs: list = None       # the plants of the scenes' pots (scenes.dress): (x, y, z, size)
    by_moment: dict = None   # moment -> a Mesh of what is there in it alone: a prop that is `alone` in A or in B
    doors: list = None       # the doors of the houses (houses.windows): (x, y, the way out) of each, kept clear by the grass
    marks: list = None       # the named things made (Mesh.mark): what tools/map/moved.py compares between two builds
    hangs: list = None       # the triangles of `objects` that move in the wind (Mesh.hung)
    rounds: list = None      # and those of what is round (Mesh.rounded)


def shared(t, blds):
    return Shared(t['paved'], t['stairm'], edges.plan_stairs_walls(t, blds), homeless=[], room_lamps=[], street_lamps=[], herbs=[], doors=[], marks=[], by_moment={k: M.Mesh() for k in ('A', 'B', 'noon+festival', 'evening')})


HERO = ('hall', 'office', 'hut', 'cottage')       # built by hand (landmarks.market_hall, harbour.office, harbour.hut, headland.cottage)


def in_a_room(blds, x, y, z):
    """Whether (x, y, z) lies inside the walls of a house: the image of a lamp there is not seen on the water (src/scene/Lamps.h). A building made by hand is asked room by room
    (solids/rooms.py), as the ground floor of the market hall is an open arcade; any other is closed from its outline to its eave, and the lighthouse is round."""
    if math.dist((x, y), spec.LIGHTHOUSE) < lighthouse.radius(z - spec.LIGHT['floor']) - spec.LIGHT['wall']:
        return True
    for b in blds:
        if z < b['eave'] and b['poly'].contains(Point(x, y)):
            return b['kind'] not in HERO or any(r.x0 < x < r.x1 and r.y0 < y < r.y1 and z > r.floor for r in entered_rooms())
    return False


def art_replaces(key):
    """What the pieces of art replace (spec.ART): the union of one of their lists."""
    return {x for piece in spec.ART.values() for x in piece[key]}


def in_art_ground(points):
    """For each point (n, 2 or 3; x and y are the island's) whether it lies in an area whose ground stays calm (spec.ART ground, DESIGN 7.13)."""
    p = np.asarray(points, float)
    out = np.zeros(len(p), bool)
    for area in spec.ART.values():
        if area['ground']:
            x0, y0, x1, y1 = area['area']
            out |= (p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1)
    return out


def draw_houses(m, t, blds):
    """The houses of the plan into m (not the ones built by hand, HERO). Each draws from random generators of its own, seeded by its place (geo.seeded, DESIGN 7.10):
    with 1000 + its index in blds, one fill house fewer gave every house after it a new look."""
    art_houses, ways = art_replaces('houses'), houses.ways_walled(t)
    for b in blds:
        if b['kind'] in HERO:
            continue
        rng = seeded(spec.HOUSE_SEED, 'look', place(b['c']))                  # by the place of the house, not its index in blds: one house fewer re-rolls no other
        if b.get('tag') in art_houses:                                         # drawn by its art: only its solid is kept, as the collider
            with m.collider():
                houses.house(m, b, t, rng)
            if b['plinth']:                                                     # its walls go down to the lowest ground as bare plaster: up to its floor they stand behind a plinth
                houses.plinth(m, t['Hc'], b, houses.wall_foot(t['Hc'], b, t.get('hole')), level=True, stone_face=b.get('look', {}).get('plinth', True), ways=ways)
        else:
            houses.house(m, b, t, rng)


def objects(t, blds, sh, art=None):
    """The things standing on the ground, as arrays (Mesh.arrays). Each part has its own seeded generator, so a change to one leaves the rest as it was.
    `art`: the triangles (n, 3, 3) that the pieces of art draw (the town build has them): what hangs on a wall is put on the face that is drawn
    (drawn.Faces), the art's where it replaces a house. Without it only the generator's own faces are asked.
    The buildings made by hand are drawn by their art (spec.ART pieces): here they are colliders alone."""
    H = t['Hc']
    m = M.Mesh()
    tagged = {b['tag']: b for b in blds if b.get('tag')}
    art_arches = art_replaces('arches')
    draw_houses(m, t, blds)
    for a in t['arches']:                                                     # the row as one mass over its lanes
        if a.get('way') in art_arches:
            with m.collider():
                procida.lane_arch(m, a)
        else:
            procida.lane_arch(m, a)
    lintel.jambs(m, t)
    with m.collider():
        church.porch(m)
    church.board(m)
    church.nave_panes(m)
    church.nave_candles(m)
    with m.collider():
        church.church_static(m, t, blds)
    shed = tagged['shed1']
    with m.collider():
        roofs.loft(m, shed)
    roofs.roof_walls(m, shed)
    roofs.loft_life(m, shed, np.random.default_rng(35))
    favours.tide_line(m, shed)
    favours.lantern_place(m)
    chalk.chalk_drawings(m, t, blds)
    with m.collider():
        roofs.orchard(m, np.random.default_rng(32))
    roofs.crane_crates(m, tagged['shed3'], np.random.default_rng(33))
    with m.collider():
        harbour.office(m, np.random.default_rng(5))
    with m.collider():
        harbour.hut(m, np.random.default_rng(6))
    fish_shop.fish_shop(m, np.random.default_rng(34))
    fair.fair_things(m, sh.by_moment)
    trades.shops(sh.by_moment)
    with m.collider():
        landmarks.market_hall(m, np.random.default_rng(4), t)
    landmarks.hall_cheeks(m, t)
    lighthouse.shell(m); lighthouse.shaft_openings(m); lighthouse.shaft_accents(m); lighthouse.lamp_room(m); beacon.outside(m)      # the lighthouse is drawn here outside; its rooms are art (art/summit)
    with m.collider():
        lighthouse.lower_rooms(m)
    beacon.shoulder(m)
    with m.collider():
        headland.cottage(m)
    underpin.underpin(m)
    home.standing(m)
    with m.collider():
        headland.cellar(m)
    harbour.pier_and_harbour(m, skip_bollards=art_replaces('bollards'))
    with m.collider():
        harbour.sea_gate(m)
    harbour.quay_things(m)
    harbour.roof_stair_body(m)
    seagate.light_glass(m)
    harbour.quay_stone(m)
    harbour.lamps(m, skip=art_replaces('lamps'))
    aerial.irons(m)
    edges.cemetery(m, H, np.random.default_rng(15), t)
    edges.emit_stairs_walls(m, sh.plan, H)
    edges.aprons(m, t, blds)
    terraces.terrace_walls(m, t['terrace_walls'], L.TERRACE_WALL['batter'])
    sides = [LineString(run.c) for way in flights.flights_of(t, sh.plan) for _side, run in flights.runs_of(sh.plan, way)]
    built = cutwalls.winged(t, blds, sides)
    terraces.terrace_walls(m, [pc for pc in built if not pc.get('dressed')], L.CUT_WALL['batter'])
    with m.collider():
        terraces.terrace_walls(m, [pc for pc in built if pc.get('dressed')], 0.0)       # drawn with the stones of its flight (flights.stairs_of)
    cliffs.rock_faces(m, t['cliffs'])                                          # colliders: the town draws them as the ground, the rocks set into them are parts/beds.py's
    edges.emit(m, t, art=art_replaces('pieces'))
    edges.benches(m, t)
    tubs.draw_tubs(m, t)
    edges.shed_extras(m)
    edges.north_landing(m)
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
    print('feet of the houses in the hill: %d segments' % houses.hill_feet(m, t, blds, faces))
    bare = sea_watch.water_lines(m, faces)
    sh.herbs = []
    sh.homeless = scenes.dress(m, t['finds'], ground, walls, faces=faces, herbs=sh.herbs, soil=lambda x, y: float(T.surface(H, x, y)),
                               by_moment=sh.by_moment)
    sh.street_lamps, bare_walls = streetside.furnish(m, faces)                 # windows, doors and lanterns on the bare walls of the lanes
    sh.homeless += bare_walls
    sh.homeless += fair.hung(m, faces, ground)                                                     # the fair's bunting and bulbs, on what is drawn
    sh.room_lamps, none = scenes.room_lamps(m, t['finds'], faces)
    sh.homeless += none + bare
    sh.doors = m.doors
    sh.marks = m.marks + [(p.kind, p.key, p.x, p.y, p.z) for p in t['plants']]
    sh.hangs, sh.rounds = m.hangs, m.rounds
    return m.arrays()
