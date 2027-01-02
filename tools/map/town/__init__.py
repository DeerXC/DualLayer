"""The island as the town of the game (data/town.dlt): every triangle with its kind and material; the places and streets; the things that change;
the lamps, the plan of the map and the rules of the day.

The island is built in x east, y north, z up; the game is x east, y up, z north (left-handed): (x, y, z) goes to (x, z, y). The island is built once, and every
triangle but the ferry's (ferries) and those the night of the aerial decides on (of_the_night) is written in all four prop states (docs/DESIGN.md 12.1: the storm state is the same island under the light of the night); what the body can stand on is solid or terrain, what is only
drawn (windows, treads) is overlay. The plants are instances of a few prototypes (plants.py).
"""
import functools
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, box

import dlt
import kept
import moved
from island import fleet, ground as G, land as L, mesh as M, palette as P, rules, shade, spec, terrain as T, world
from island.geo import spline
from island.parts import flights as flights_
from island.solids import cottage, hut, office as solid_office
from island.parts.stonework import footprint
from island.parts import aerial, banks, beacon, beacon_steps, beds, blocks, boulders, church, edges, favours, ferry, fish_shop, grass, harbour, home, houses, lighthouse, lintel, looks, planting, quayside, radio_room, scenes, sea_watch, seagate, stage, studio, trades, wreck

from . import art, dds, indoors, png
from .tufts import grass_of
from .materials import Materials, accent, fit, hex_colour
from .places import places_of, streets_of
from .plan import plan_of
from .plants import plants_of

# the moments of a box of a thing as prop states; one of fewer states names them, "evening+noon" (states_of)
MOMENT = {"A": dlt.INTACT, "B": dlt.STORM, "AB": dlt.ALL_STATES, "noon": dlt.NOON, "evening": dlt.EVENING, "festival": dlt.FESTIVAL, "mended": dlt.NIGHT_MENDED, "broken": dlt.NIGHT_BROKEN}
ROOT = Path(__file__).resolve().parents[3]          # the repository: spec.ART names its files from there
SEA_BED_Z = T.SEA_FLOOR    # the floor under the sea beyond the ring of the ground: the level of the sea bed of the ring


def to_game(v):
    """Island coordinates (..., 3) to the game's: x, z up, y."""
    return np.asarray(v)[..., [0, 2, 1]]


class Soup:
    """Triangles of the town with, for each, its material and kind (lists that are joined at the end)."""

    def __init__(self):
        self.parts = []

    def add(self, V, ids, kind):
        n = len(V)
        self.parts.append((np.asarray(V, np.float32).reshape(n, 3, 3), np.broadcast_to(np.asarray(ids, np.uint16), (n,)),
                           np.broadcast_to(np.asarray(kind, np.uint8), (n,))))

    def arrays(self):
        return [np.concatenate([p[k] for p in self.parts]) for k in range(3)]


def sea(mats, soup):
    """The bed far out and the water (the game does not draw it, its sea round the eye is the water seen: the water only says
    where a body is in it)."""
    x0, x1, y0, y1 = T.X0 - 15, T.X1 + 15, T.Y0 - 15, T.Y1 + 15
    z = SEA_BED_Z
    soup.add([[(x0, y0, z), (x1, y0, z), (x1, y1, z)], [(x0, y0, z), (x1, y1, z), (x0, y1, z)]], mats.plain("sea bed", (0.55, 0.50, 0.46)), dlt.TERRAIN)
    water = mats.plain("water", (0.30, 0.48, 0.62))
    xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    quads = []
    for (a, b, c, d) in ((x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1), (xm, ym, x1, y1)):
        w = spec.WATER_Z
        quads += [[(a, b, w), (c, b, w), (c, d, w)], [(a, b, w), (c, d, w), (a, d, w)]]
    soup.add(quads, water, dlt.WATER)


def states_of(moment):
    """The prop states of a box of a thing: a name of MOMENT, or some joined by +."""
    return sum(MOMENT[m] for m in moment.split("+"))


def things_of(t, blds, mats):
    """The things of the town in the game's coordinates: the marks of the table of finds and the things of the questions."""
    out = []
    plan = world.shared(t, blds).plan
    walls = world.wall_faces(blds, plan)                                # the faces a drawn mark is put on
    for th in scenes.read_things(walls, t["finds"]) + lintel.stall_things(t, plan) + lighthouse.keeper_things(blds)[0] + aerial.aerial_things() + fish_shop.awning_things() + [fish_shop.wind_cloth_thing()] + [favours.candles_thing(), favours.lantern_thing()] + radio_room.room_things() + studio.door_things() + church.board_things() + lighthouse.tin_things() + [sea_watch.lines_thing(), sea_watch.bag_thing()] + home.things():
        boxes = [(state, states_of(moment), mats.thing(mat), (c[0], c[2], c[1]), (hf[0], hf[2], hf[1]), (rest[0] if rest else 0.0), looks.in_game(rest[1] if len(rest) > 1 else '', hf))
                 for state, moment, mat, c, hf, *rest in th["boxes"]]           # rest: the yaw, and the look: its name (island/parts/looks.py) or its parts
        h = th["handle"]
        out.append((th["name"], th["verb"], (h[0], h[2], h[1]), boxes, th["item"], th["after"], th["text"], looks.label(th["name"])))
    return out


def first_frame():
    """(yaw, pitch) of the first frame: toward the sea gate with the lighthouse in the picture, looking a little up (docs/DESIGN.md 10.6)."""
    return spec.FIRST_FRAME_YAW, spec.FIRST_FRAME_PITCH


FERRIES = ((ferry.day_ferry, ferry.day_wash, dlt.NOON), (ferry.last_ferry, None, dlt.FESTIVAL))      # one ship in two places, each in one prop state


def ferry_polygons(m, role, solid):
    """Which triangles of the ferry `m` are polygons of the town and no art: her glass, which the shader knows by its polygon, her solids, and what hangs in the wind, which moves by its vertices."""
    own = (solid == M.COLLIDER) | np.isin(role, FLAT)
    own[[i for i, *_rest in m.hangs]] = True
    return own


def ferries(out, mats):
    """What of the ferry (parts/ferry.py) is no art (ferry_polygons), and the sheets of her wash, with the mask of their one prop state (docs/ARCHITECTURE.md, One island)."""
    for make, wash, state in FERRIES:
        ship = make()
        V, C, _e, _k, _s, role, solid = ship.arrays()
        own = ferry_polygons(ship, role, solid)
        out.hang(ship.hangs, out.triangle_count(), own)
        parts = [(V[own], C[own], role[own], solid[own])]
        if wash is not None:
            V, C, _e, _k, _s, role, solid = wash().arrays()
            parts.append((V, C, role, solid))
        for V, C, role, solid in parts:
            out.add_triangles(to_game(V), np.full(len(V), state, np.uint8), np.where(solid == M.COLLIDER, dlt.COLLIDER, dlt.OVERLAY).astype(np.uint8), mats.many(role, C))


FLAT = (M.ROLE_ID["glass"], M.ROLE_ID["lit"])
RAMP_MAP = ROOT / "build" / "art" / "rock_ramp.png"      # art.RAMP as a file: the occlusion map of every piece of on_the_ramp


def ferry_art():
    """The ferry as two pieces of art on the ramp of shades (on_the_ramp): normals that go round her hull and the shade of her own corners (island/shade.py), which polygons of the town have not."""
    pieces = []
    for make, _wash, state in FERRIES:
        ship = make()
        V, C, _e, _k, _s, role, solid = ship.arrays()
        own = ~ferry_polygons(ship, role, solid)
        tris, colour, role = np.asarray(V[own], float), np.rint(np.asarray(C[own]) / 0.02).astype(int), role[own]
        normals = shade.smooth_normals(tris, fleet.SHADE["crease"])
        sky = shade.own_shade(tris, normals, fleet.SHADE)
        meshes = []
        for (kind, *rgb) in np.unique(np.column_stack([role, colour]), axis=0):
            one = (role == kind) & (colour == rgb).all(1)
            meshes.append(on_the_ramp(tris[one], normals[one], sky[one], tuple(c * 0.02 for c in rgb), int(kind), states=state))
        pieces.append(("ferry %d" % state, meshes, RAMP_MAP))
        print("ferry: %d triangles, %d meshes" % (len(tris), len(meshes)))
    return pieces


HALF, UP, DOWN = dlt.EVENING | dlt.FESTIVAL | dlt.SAIL_HALF, dlt.FESTIVAL | dlt.SAIL_UP, dlt.INTACT | dlt.SAIL_DOWN      # the looks of the sail, each in the states that show it (src/scene/SceneData.h SailIn)


ROUND = dict(crease=50.0, under=0.45, step=0.02)      # what is round (Mesh.rounded): an edge of more than `crease` degrees stays one; the share of the sky that a side looking down sees; the step of its colours


def round_of(hangs, rounds, role):
    """Which triangles of a mesh are drawn by round_art: those of what is round, but what moves in the wind or shines by itself is a polygon of the town."""
    own = np.zeros(len(role), bool)
    own[rounds] = True
    own[[i for i, *_rest in hangs]] = False
    return own & ~np.isin(role, FLAT)


def round_art(name, V, C, role, states):
    """What is round among the things of the town (fruit, jugs, baskets, barrels) as a piece of art on the ramp of shades: a polygon has one normal, and an apple of them was a cut stone. The shade
    of a side comes from the way it looks: down and aside lies the next one of the heap. Rejected: finer polygons, because their edges still show from near and a crate of apples costs four times as many."""
    tris = np.asarray(V, float)
    normals = shade.smooth_normals(tris, ROUND["crease"])
    sky = ROUND["under"] + (1.0 - ROUND["under"]) * T.smooth(-0.4, 0.7, normals[..., 2])
    colour, meshes = np.rint(np.asarray(C) / ROUND["step"]).astype(int), []
    for (kind, *rgb) in np.unique(np.column_stack([role, colour]), axis=0):
        one = (role == kind) & (colour == rgb).all(1)
        meshes.append(on_the_ramp(tris[one], normals[one], sky[one], tuple(c * ROUND["step"] for c in rgb), int(kind), states=states))
    print("%s: %d triangles, %d meshes" % (name, len(tris), len(meshes)))
    return (name, meshes, RAMP_MAP)


STILL = (0.0,) * 5                                  # of the everyday swell nothing: people stand and sit on the stage and in the boats of its public


def of_the_stage(out, mats, put):
    """The stage of the festival (parts/stage.py) before the storm: its boats and the public's, each a run of polygons that rides the surge as one body, and the lanterns. `put`: of_the_night."""
    def shining(lights, states, aboard=dlt.ABOARD_NONE):
        for colour, own, m in lights:
            V = to_game(m.arrays()[0])
            out.hang(m.hangs, out.triangle_count(), np.ones(len(V), bool), aboard)
            out.add_triangles(V, np.full(len(V), states, np.uint8), np.full(len(V), dlt.OVERLAY, np.uint8), np.full(len(V), mats.sail_light(colour, own), np.uint16))

    def lanterns(tops, aboard=dlt.ABOARD_NONE):
        lit, plain = M.Mesh(), M.Mesh()
        for top in tops:
            stage.lantern_paper(lit, top, 0.16)
            stage.lantern_paper(plain, top, 0.16, lit=False)
        put(plain, HALF, aboard=aboard)
        shining([(stage.LANTERN, False, lit)], UP, aboard)
    m = M.Mesh()
    tops = stage.lantern_line(m)
    put(m, HALF)
    put(m, UP)
    lanterns(tops)
    m = M.Mesh()
    tops = stage.to_the_peak(m)
    put(m, UP)
    lit = M.Mesh()
    for top in tops:
        stage.lantern_paper(lit, top, 0.16)
    shining([(stage.LANTERN, False, lit)], UP)

    first = out.triangle_count()
    m = M.Mesh()
    stage.stage_hulls(m)
    put(m, dlt.INTACT, drawn_kind=dlt.SHELL)
    m = M.Mesh()
    stage.on_the_boats(m)
    put(m, dlt.INTACT)
    m = M.Mesh()
    for top in stage.rail_places():
        stage.caps(m, top, 0.16)
    put(m, HALF, aboard=dlt.ABOARD_STAGE)
    put(m, UP, aboard=dlt.ABOARD_STAGE)
    lanterns(stage.rail_places(), aboard=dlt.ABOARD_STAGE)
    m = M.Mesh()
    stage.drum(m)
    put(m, UP)
    for look, states in (("half", HALF), ("up", UP), ("down", DOWN)):
        m = M.Mesh()
        stage.rigging(m, look)
        put(m, states, aboard=dlt.ABOARD_STAGE)
    shining(stage.lit_sail(), UP, aboard=dlt.ABOARD_STAGE)
    out.afloat.append((*stage.middle(), first, out.triangle_count() - first, *STILL))
    for k in range(len(spec.STAGE_PUBLIC["boats"])):
        first = out.triangle_count()
        m = M.Mesh()
        stage.public_hull(m, k)
        put(m, UP, drawn_kind=dlt.SHELL)
        m = M.Mesh()
        lit = M.Mesh()
        for top in stage.public_lanterns(k):
            stage.caps(m, top, 0.15)
            stage.lantern_paper(lit, top, 0.15)
        lit.hangs, m.hangs = [], []                          # the boat's own rolling swings them enough, and a vertex carries one of the two
        put(m, UP)
        shining([(tuple(spec.STAGE_PUBLIC["glow"] * c for c in stage.LANTERN), False, lit)], UP)
        out.afloat.append((*stage.public_place(k)[0], first, out.triangle_count() - first, *STILL))


def sun_windows():
    """The windows that the sun of noon falls in at (spec.SUN_WINDOWS), in the game's coordinates: all of them look south, so the way along is east and the room lies north."""
    o, c, h = spec.OFFICE, spec.COTTAGE, spec.HUT
    found = [(x, o["y0"] + o["wall"], low, low + high, 0.5) for x, low, high in o["windows"]]                                      # (x, y of the face in the room, sill, head, half wide)
    found += [(cottage.cottage_x(u), cottage.cottage_y(c["thick"]), low, high, 0.5 * wide) for u, wide, low, high in cottage.cottage_windows()]
    found += [(h["c"][0] + u, h["c"][1] - h["d"] / 2 + h["wall"], low, high, 0.5 * wide) for wall, u, wide, low, high in hut.hut_windows() if wall == "south"]
    return [(x, 0.5 * (low + high), y, 0.5 * (high - low), half, 0.0, 0.0, spec.SUN_WINDOWS["depth"]) for x, y, low, high, half in found]


def sun_things(placed):
    """The furniture that stands in that sun and throws its shadow (spec.SUN_WINDOWS): the two corners of each box, in the game's coordinates; `placed`: the finds where they stand."""
    o, h, s = spec.OFFICE, spec.HUT, spec.SUN_WINDOWS
    wide, deep, high = s["table"]
    west, south = h["c"][0], h["c"][1] - h["d"] / 2
    found = []
    def stand(x0, x1, y0, y1, z0, z1):
        found.append((x0, z0, y0, x1, z1, y1))
    for room, floor, names in (("ground_room", spec.QUAY_Z, ("chest", "bench", "flags")), ("upper_room", solid_office.SILL_Z, ("table", "settle", "chests"))):
        for name in names:
            x0, x1, v0, v1, top = o[room][name]
            stand(x0, x1, o["y0"] + v0, o["y0"] + v1, floor + (top - s["top"] if name in ("table", "flags", "bench") else 0.0), floor + top)
    (place,) = [f.xy for f in placed if f.id == "cottage table"]
    for (x, y), floor in ((place, spec.COTTAGE_PAD), ((west + h["table"][0], south + h["table"][1]), h["floor"])):
        stand(x - wide / 2, x + wide / 2, y - deep / 2, y + deep / 2, floor + high - s["top"], floor + high)
    u0, u1, v0, v1, top = h["chest"]
    stand(west + u0, west + u1, south + v0, south + v1, h["floor"], h["floor"] + top)
    return found


def of_the_night(out, mats, t, by_moment):
    """The flames of the church's candles and what the people of the shelter brought, the line of the water on the studio's wall, in the storm night, and the stage, whole before the storm and broken after it, the lintel of the stall stair and its prop before it; and what depends on whether the aerial was mended (docs/DESIGN.md 8.8): the boats of the harbour, there before the storm and in the night of a mended aerial, some of
    them nearer the quay in that night, and the wreck of the night of a broken one; and `by_moment`, the keeper's bench, which the storm moves (world.Shared). The game stores each once and draws it by its mask (src/scene/TownBake.h Bake)."""
    def put(m, states, solid_kind=dlt.OVERLAY, drawn_kind=dlt.OVERLAY, aboard=dlt.ABOARD_NONE, but=None):
        """Adds a mesh in `states` (a mask, or one for each triangle), what it says is solid as `solid_kind`; `aboard`: what hangs in it rides on that boat (dlt.ABOARD_); `but`: its triangles that are drawn elsewhere; which of its triangles were added."""
        V, C, _e, _k, _s, role, solid = m.arrays()
        kept = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1) > 1e-9   # a hull has triangles of no area at its bow
        kept = kept if but is None else kept & ~but
        kinds = np.select([solid == M.COLLIDER, solid == 1], [dlt.COLLIDER, solid_kind], drawn_kind).astype(np.uint8)
        tris = to_game(V[kept])
        shell = kinds[kept] == dlt.SHELL
        tris[shell] = tris[shell][:, [0, 2, 1]]                           # the swap of y and z mirrors, and the game goes by the side a shell is wound to
        out.hang(m.hangs, out.triangle_count(), kept, aboard)
        out.add_triangles(tris, np.broadcast_to(np.asarray(states, np.uint8), len(V))[kept], kinds[kept], mats.many(role, C)[kept])
        return kept
    for make, states in ((art_cloth, dlt.ALL_STATES), (quayside.crane_hook, dlt.ALL_STATES), (church.nave_shelter, dlt.STORM), (studio.mud_line, dlt.STORM), (home.pale_trace, dlt.INTACT),
                         (functools.partial(lintel.propped_lintel, t=t), dlt.INTACT), (stage.solids, dlt.INTACT), (stage.ashore, dlt.INTACT), (stage.quay_benches, dlt.INTACT), (stage.made_ready, HALF), (stage.broken, dlt.STORM), (fish_shop.awning_whole, dlt.INTACT)):
        m = M.Mesh()
        make(m)
        put(m, states)
    for make, states in ((stage.thrown_hull, dlt.STORM), (stage.washed_up, dlt.STORM), (functools.partial(lighthouse.shaft_openings, room=True), dlt.ALL_STATES)):
        m = M.Mesh()
        make(m)
        put(m, states, drawn_kind=dlt.SHELL)
    for up, states in gate_places():
        m = M.Mesh()
        harbour.sea_gate_at(m, up)
        put(m, states)
    for moment, m in by_moment.items():
        put(m, states_of(moment), dlt.SOLID, but=round_of(m.hangs, m.rounds, m.arrays()[5]))

    def afloat(make, states, x, y, share, rope=(0.0,) * 4, **how):
        """What `make` builds as a run of polygons of its own, which rides the water as one body with its middle at (x, y); `rope`: x, y of its end on the stone and of its end on that body."""
        m, first = M.Mesh(), out.triangle_count()
        make(m)
        put(m, states, **how)
        out.afloat.append((x, y, first, out.triangle_count() - first, share, *map(float, rope)))
    nights = [(boat, dlt.INTACT | (dlt.NIGHT_MENDED if nightly else 0)) for boat, nightly in harbour.day_boats()] + [(boat, dlt.NIGHT_MENDED) for boat in harbour.berths()]
    for boat, states in nights:
        afloat(functools.partial(harbour.float_all, boats=[boat]), states, *boat[1:3], harbour.swell(boat[0]), drawn_kind=dlt.SHELL)
    for ropes, states in ((harbour.fair_ropes(), dlt.INTACT | dlt.NIGHT_MENDED), (harbour.berth_ropes(), dlt.NIGHT_MENDED)):
        for boat, stone, end, make in ropes:
            afloat(make, states, *boat[1:3], harbour.swell(boat[0]), (*stone[:2], *end[:2]))
    for make, kind in ((wreck.boat, dlt.SHELL), (wreck.sail, dlt.OVERLAY)):
        afloat(make, dlt.NIGHT_BROKEN, *spec.WRECK['at'][:2], spec.WRECK['swell'], drawn_kind=kind)
    for make, hull, x, y, share in stage.adrift():
        afloat(make, dlt.STORM, x, y, share, drawn_kind=dlt.SHELL if hull else dlt.OVERLAY, aboard=dlt.ABOARD_LOST)       # (of them the rags of the sail alone hang)
    of_the_stage(out, mats, put)
    for part, colour in enumerate(church.FLAME):                           # a flame's own colours: in the one accent of what shines it was lost on a wall that a candle lights
        m = church.nave_flames(part)
        if part == 2:                                                      # (the fire of the stove in the tone of a flame's tip)
            harbour.stove_fire(m)
        V = to_game(m.arrays()[0])
        flame = out.add_material("lit flame %d" % part, colour, colour, True, True)      # KEEP IN SYNC: BurnsByItself in src/scene/TownBake.h
        out.add_triangles(V, np.full(len(V), dlt.STORM, np.uint8), np.full(len(V), dlt.OVERLAY, np.uint8), np.full(len(V), flame, np.uint16))


    red = spec.GATE_WORK["signal"]
    for colours, lit, states in ((red["red"], True, dlt.NIGHT_MENDED), (red["dark"], False, dlt.INTACT | dlt.NIGHT_BROKEN)):      # three red lights: the harbour is closed. A red of its own: in the warm accent they were three more lanterns
        for lens, colour in enumerate(colours):
            m = M.Mesh()
            seagate.signal_glass(m, lens)
            V = to_game(m.arrays()[0])
            glass = out.add_material("lit signal %d" % lens, colour, colour, True, True) if lit else mats.plain("signal %d" % lens, colour)      # KEEP IN SYNC: BurnsByItself in src/scene/TownBake.h
            out.add_triangles(V, np.full(len(V), states, np.uint8), np.full(len(V), dlt.OVERLAY, np.uint8), np.full(len(V), glass, np.uint16))


def footings(t, plan):
    """The treads of every flight as triangles, for the feet of the figures alone (src/scene/Town.h BuildFooting): the body walks the ramp under them, and a foot set on
    that ramp hung over the front of a tread and sank into its back by up to half a riser. A flight drawn by art has its treads at the same places (art/harbour/look.py)."""
    tris = []
    for item in plan:
        if item[0] == 'flight':
            for tr in flights_.laid(plan, item, lambda x, y: T.surface(t['Hc'], x, y)):
                a0, b0, a1, b1 = ((*q, tr.top) for q in (tr.a0, tr.b0, tr.a1, tr.b1))
                tris += [(a0, a1, b1), (a0, b1, b0)]
    return np.array(tris, np.float64).reshape(-1, 3, 3)


def in_house(blds, tris):
    """Which triangles (n, 3, 3) lie within a house: their middle in its plan and not under its lowest ground, since a cliff may begin right under a wall (the keeper's house:
    without the height 20 m of the hill below it were left out, and the sky showed through)."""
    x, y, z = tris.mean(axis=1).T
    inside = np.zeros(len(tris), bool)
    for b in blds:
        inside |= shapely.contains_xy(b["poly"], x, y) & (z > b["low"] - 0.3)
    return inside


def make_town(record=None):
    """The `dlt.TownFile` of the island. A dict given as `record` receives the snapshot of the island that moved.py compares between two builds."""
    t, blds = kept.world(fresh=True)
    sh = world.shared(t, blds)
    out = dlt.TownFile(sea=-0.2)                                       # the game's sea lies 0.2 m under the water of the harbour: no two planes at one height
    mats = Materials(out)
    soup = Soup()
    gv, _cell = G.triangles(t)                                         # the ground: terrain, level cells merged, one material: its colour is
    ground = mats.plain("ground", hex_colour(P.GROUND["grass"]))       # the map of the kinds (ground_of), the material's only where a town has none
    kinds = G.kinds(t)
    rock = boulders.as_rocks(t["boulders"])                            # the boulders on the grass (parts/boulders.py)
    skin = t["rock"]                                                   # the rock (parts/sculpted.py)
    rock_v = np.concatenate([beds.rock_mesh(rock)[0], skin.tris])      # both as solids; what is drawn of them is rock_art
    flights = edges.flight_covers(sh.plan, t['Hc'])        # under the treads the ramp is a collider, and what is drawn lies lower
    low, fine = G.beside_walls(gv, edges.bank_rules(sh.plan, t['Hc']), L.BANK_STRIP['cell'])      # and beside the walls at their corners
    seen = np.concatenate([gv[~low], fine])
    under, drawn, walls = G.under_flights(seen, flights, L.STAIR['under'])
    cut = low.copy()
    cut[~low] = under[:(~low).sum()]
    drawn = np.concatenate([drawn, fine[~under[(~low).sum():]]])
    hidden = in_house(blds, gv) & G.drawn_as_rock(kinds, gv)       # the hill inside a house of the art is not drawn, or it stands in the room
    laid_stone = mats.many([M.ROLE_ID["masonry"]], [blocks.tone(M.P["stone"], L.TERRACE_WALL["tone"]["face"])])[0]
    bare_rock = mats.many([M.ROLE_ID["rock"]], [hex_colour(L.ROCK["colour"])])[0]
    wall = banks.bank_faces(gv, t)                                           # the ground that stands beside a way as a wall (parts/banks.py)
    held = banks.walled(gv, wall, t, blds)                                     # and of it what is laid stone; the rest is bare rock
    soup.add(gv, np.select([held, wall], [laid_stone, bare_rock], ground), np.where(cut | hidden, dlt.COLLIDER, np.where(wall, dlt.SOLID, dlt.TERRAIN)))
    faces = np.asarray(t["cliffs"]["tris"], np.float64)                # the faces of the cliffs are drawn as the ground is, smooth, by the map of the kinds
    faces = faces[~in_house(blds, faces)]                     # (their colliders are world.objects')
    soup.add(faces, ground, dlt.TERRAIN)
    n_ground = len(gv) + len(faces)
    out.ground = ground_of(t, kinds)
    out.shore = shore_of(t)
    stairs = flights_.stairs_of(t, blds, sh.plan)
    quay = quayside.quayside_of(t, blds, on_the_quay(t, blds, sh.plan))
    light, sea_gate = beacon_steps.steps_of(t), seagate.seagate_of()
    laid = np.concatenate([stairs[0], quay[0], light[0], lighthouse.lime()[0]])                        # what is drawn as art made here: the laid stones and the tower
    objects = world.objects(t, blds, sh, art=np.concatenate([art_triangles(), laid]))
    if record is not None:
        record.update(moved.take(t, blds, sh, objects, gv))
    ov, oc, _oe, _ok, _os, orole, osolid = objects
    soup.add(ov, mats.many(*indoors.of_triangles(ov, orole, oc)), np.select([osolid == M.COLLIDER, osolid == 1], [dlt.COLLIDER, dlt.SOLID], dlt.OVERLAY))
    soup.add(rock_v, mats.many([M.ROLE_ID["rock"]], [M.P["rock"]])[0], dlt.COLLIDER)     # the rocks: they stop the body and the camera
    soup.add(np.concatenate([footings(t, sh.plan), beacon.stair_feet()]), ground, dlt.FOOTING)
    # the stones and planks that lie 1 to 2 cm over the floor the body walks: its feet sank into them. The material's name tells them from treads.
    soup.add(quay[5], mats.plain('paving trodden', hex_colour(P.GROUND['quay'])), dlt.FOOTING)
    sea(mats, soup)
    drawn = np.concatenate([drawn, walls])
    face = banks.bank_faces(drawn, t)
    soup.add(drawn, np.select([banks.walled(drawn, face, t, blds), face], [laid_stone, bare_rock], ground), np.where(face, dlt.OVERLAY, dlt.TERRAIN))
    caps = M.Mesh()
    banks.lay_coping(caps, gv, held, t)
    cv, cc, _e, _k, _s, crole, _solid = caps.arrays()
    soup.add(cv, mats.many(crole, cc), dlt.OVERLAY)
    art_ground(soup, ground, flights)                                  # the ground that is art, through the shader of the terrain (DESIGN 7.13)
    V, ids, kinds = soup.arrays()
    scree = M.Mesh()
    boulders.lay_scree(scree, t['scree'])
    sv, sc, _e, _k, _s, srole, _solid = scree.arrays()
    soup.add(sv, mats.many(srole, sc), dlt.OVERLAY)                    # the small stones lie in the grass: it does not keep clear of them
    stands = np.concatenate([V[(kinds == dlt.SOLID) | (kinds == dlt.OVERLAY)], rock_v, art_triangles(), laid])     # what is drawn beside the ground, which grass keeps clear of
    out.grass = grass_of(grass.tufts(t, blds, V[kinds == dlt.TERRAIN], stands, sh.doors))
    V, ids, kinds = soup.arrays()
    is_rock = np.zeros(len(V), bool)                                    # the ground's: its colliders and the faces of the cliffs (parts/cliffs.py) are read on
    is_rock[:n_ground] = True                                             # the map from the height field, not as buildings
    is_rock[n_ground:n_ground + len(ov)] = orole == M.ROLE_ID["rock"]
    is_rock[n_ground + len(ov):n_ground + len(ov) + len(rock_v)] = True
    V = to_game(V).astype(np.float32)
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    keep = np.linalg.norm(n, axis=1) > 1e-9
    turned = round_of(sh.hangs, sh.rounds, orole)                          # drawn by round_art
    keep[n_ground:n_ground + len(ov)] &= ~turned
    V, ids, kinds, n, is_rock = V[keep], ids[keep], kinds[keep], n[keep], is_rock[keep]
    flip = np.isin(kinds, (dlt.TERRAIN, dlt.WATER)) & (n[:, 1] < 0)        # the ground and the water are drawn from above: their front faces up
    V[flip] = V[flip][:, [0, 2, 1]]
    out.hang([(n_ground + i, *rest) for i, *rest in sh.hangs], out.triangle_count(), keep)
    out.add_triangles(V, np.full(len(V), dlt.ALL_STATES, np.uint8), kinds, ids)
    fs = t["finds"]
    out.finds = fs                                                     # (not written: data/slice.csv is made from it, dlmap build)
    from . import homes_tsv                                           # (here: it reads this package's ROOT)
    out.homes = homes_tsv.home_rows(blds)                                   # (nor these: data/doors.tsv)
    out.lamps = [(x, z, y, r, accent("A"), i, f, lit_in(dark)) for (x, y, z, r, i, f, dark) in harbour.town_lamps() + scenes.scene_lamps(fs, sh.marks) + scenes.room_lights(sh.room_lamps) + street_lights(sh.street_lamps) + church.candle_lights() + stage.lights() + [stage.practice_light(), lintel.prop_light(t)]]   # every lamp the warm accent of A (palette)
    out.lamps += [(x, z, y, r, colour, i, f, lit_in(dark)) for (x, y, z, r, colour, i, f, dark) in (studio.safelight(),)]                  # but the red one of the darkroom
    out.lamps += [(x, z, y, r, accent("A"), i, f, lit_in(dark)) for (x, y, z, r, i, f, dark) in houses.court_lights(blds) + trades.shop_lamps()]
    out.lamps += [(x, z, y, r, spec.DAYLIGHT["colour"], i, 0.0, lit_in(("evening", "festival", "storm"))) for (x, y, z, r, i) in (*spec.DAYLIGHT["lights"], *trades.shop_daylight())]
    out.lamps = [(*lamp, world.in_a_room(blds, lamp[0], lamp[2], lamp[1])) for lamp in out.lamps]
    out.sun_windows = sun_windows()
    out.sun_things = sun_things(t["finds"])
    out.rooms = [(r.name, r.round, r.x0, r.y0, r.x1, r.y1, r.floor, r.high) for r in indoors.rooms_walked()]
    out.places = places_of(t)
    out.streets = streets_of(t)
    out.things = things_of(t, blds, mats)
    sx, sy, _sz = spec.FIRST_FRAME
    out.spawn = (sx, spec.QUAY_Z + 0.05, sy)
    out.yaw, out.pitch = first_frame()
    out.plan = plan_of(t, V, kinds, is_rock)
    out.rules = rules.cooked()                                         # the rules of the day (docs/DESIGN.md 3.14), read by src/scene/Ledger.h
    rounds = [round_art('round things', ov[turned], oc[turned], orole[turned], dlt.ALL_STATES)]
    for moment, m in sh.by_moment.items():
        V, C, _e, _k, _s, role, _solid = m.arrays()
        own = round_of(m.hangs, m.rounds, role)
        rounds.append(round_art('round things ' + moment, V[own], C[own], role[own], states_of(moment)))
    art_of(out, mats, [*rounds, rock_art(rock, t["Hc"]), sculpted_art(skin), stone_art('island stairs', *stairs), stone_art('island quay', *quay[:5]), stone_art('lighthouse stair', *light), tower_art(), stone_art('sea gate', *sea_gate), *(stone_art('sea gate raised %.1f' % up, *seagate.moving_of(up), states) for up, states in gate_places()), *ferry_art()])
    of_the_night(out, mats, t, sh.by_moment)
    ferries(out, mats)                                                 # after the plan: the map on paper is the island's, without a ship
    plants_of(out, mats, t["plants"] + planting.herbs(t["Hc"], sh.herbs) + planting.flowers(art_marks()) + planting.borders(t, blds) + planting.falls(t) + planting.ledges(t))
    return out


def street_lights(lanterns):
    """The lights of the lanterns on the walls of the lanes as the town file has them (spec.STREET_LANTERN)."""
    s = spec.STREET_LANTERN
    return [(x, y, z, s["range"], s["intensity"], 0.05, dark) for x, y, z, dark in lanterns]


def lit_in(dark):
    """The prop states a lamp burns in: all but those it is dark in (spec.LAMP_NIGHTS)."""
    return dlt.ALL_STATES & ~sum({"noon": dlt.NOON, "evening": dlt.EVENING, "festival": dlt.FESTIVAL, "storm": dlt.STORM}[state] for state in dark)


def ground_of(t, kinds):
    """The map of the kinds of ground and how the terrain's shader draws it (dlt.TownFile.ground, docs/DESIGN.md 7.13): the colour of each kind fitted to each
    moment as a material is, the numbers of land.py, and for each texel its kind and its brush. The map lies over land.BOX; the island's y is the game's z."""
    names = L.GROUND["kinds"] + ("grass_high", "scrub")
    col_a = [fit(hex_colour(P.GROUND[n]), "A") for n in names]
    col_b = [fit(hex_colour(P.GROUND_B.get(n, P.GROUND[n])), "B") for n in names]
    slow = (*L.GREYER, L.SCRUB["size"], L.SCRUB["share"], L.BRUSH_WAVE, L.BLEND)
    return (L.GROUND["texel"], T.X0, T.Y0, col_a, col_b, slow, np.stack([kinds, G.brushes(kinds, t["Hc"]) + np.uint8(L.GROUND["worn"]["flag"]) * G.worn(t, kinds)], axis=-1))


def shore_of(t):
    """The distance of the sea from the coast (dlt.TownFile.shore, docs/DESIGN.md 6.6): the terrain's distance to the coast polygon (terrain.ground d_out) at
    each point of its grid, in steps of land.SHORE metres, held at 255. The texels' centres are the grid's points, so the map's edge lies half a point outside
    land.BOX; the island's y is the game's z. The glowing sea reads it, so the glow of the shore follows the island's outline and
    the mole's, on whose stone the sea breaks as on the coast; posts and hulls, which stand in the water, are not in it."""
    step = L.SHORE["step"]
    mole = LineString(spline(spec.MOLE, 60)).buffer(spec.MOLE_WIDTH / 2, cap_style="flat")
    rows, cols = np.indices(t["d_out"].shape)
    metres = np.minimum(t["d_out"], shapely.distance(shapely.points(T.X0 + cols * T.RES, T.Y0 + rows * T.RES), mole))
    distances = np.minimum(np.rint(metres / step), 255).astype(np.uint8)
    return (T.RES, T.X0 - 0.5 * T.RES, T.Y0 - 0.5 * T.RES, step, distances)


def art_ground(soup, ground, flights):
    """The ground that a piece of art models, the mound of the cellar: the meshes of role grass, added as terrain of the material
    `ground`, so the terrain's shader draws them with the map of the kinds as it draws the generator's ground (DESIGN 7.13),
    cut out from under the treads of the `flights` as that is; art_of leaves them out."""
    for area in spec.ART.values():
        for _name, meshes, _ao in art.baked(ROOT / area["baked"]):
            for m in meshes:
                if m.role == M.ROLE_ID["grass"]:
                    tris = m.positions[m.indices]
                    cut, drawn, walls = G.under_flights(tris, flights, L.STAIR['under'])
                    soup.add(np.concatenate([tris[~cut], drawn, walls]), ground, dlt.TERRAIN)


@functools.lru_cache(maxsize=1)
def art_pieces():
    """The baked pieces of every area of spec.ART (art.baked), read once. Of the market's rock, what lies where the lighthouse's own shoulder of rock stands (parts/beacon.py calm) is left out."""
    out = []
    for area in spec.ART.values():
        for name, meshes, ao in art.baked(ROOT / area["baked"]):
            if name == "rock":
                mids = [m.positions[m.indices].mean(axis=1) for m in meshes]
                meshes = [m._replace(indices=m.indices[~shapely.contains_xy(beacon.calm(), p[:, 0], p[:, 1])]) for m, p in zip(meshes, mids)]
            if name in spec.ART_CLOTH:
                meshes = [m._replace(indices=m.indices[~loose_cloth(m)]) for m in meshes]
                meshes = [m for m in meshes if len(m.indices)]
            out.append((name, meshes, ao))
    return out


def loose_cloth(m):
    """Which triangles of an art mesh are cloth that hangs free: those of a sheet that stand upright (the slope of an awning does not)."""
    a, b, c = np.moveaxis(m.positions[m.indices], 1, 0)
    n = np.cross(b - a, c - a)
    return (np.abs(n[:, 2]) < 0.35 * np.linalg.norm(n, axis=1)) & (m.both and m.role in (M.ROLE_ID["cloth"], M.ROLE_ID["trim"]))


def art_cloth(mesh):
    """The washing on the upper front and the hem of the awning of the pieces of spec.ART_CLOTH, which their models have as flat squares: each is taken out of the art (art_pieces) and hung here in the
    wind, in rows and columns small enough to bend. A cloth before a wall lifts away from it alone."""
    columns, rows = 0.12, 5
    for area in spec.ART.values():
        for name, meshes, _ao in art.baked(ROOT / area["baked"]):
            for m in meshes if name in spec.ART_CLOTH else ():
                squares = m.positions[m.indices[loose_cloth(m)]].reshape(-1, 6, 3)                    # two triangles each
                for square in squares:
                    corners = np.unique(np.round(square, 4), axis=0)
                    corners = corners[np.argsort(-corners[:, 2])]
                    assert len(corners) == 4, "the cloth of %s is made of squares" % name
                    way = np.cross(square[1] - square[0], square[2] - square[0])[:2]
                    way /= np.linalg.norm(way) * (-1.0 if way[1] > 0.0 else 1.0)                      # to the water
                    along = np.array([-way[1], way[0]])
                    (a, b), (c, d) = (sorted(pair, key=lambda p: p[:2] @ along) for pair in (corners[:2], corners[2:]))
                    n = max(2, round(np.linalg.norm(b - a) / columns))
                    at = lambda i, j: tuple((a * (1 - i / n) + b * i / n) * (1 - j / rows) + (c * (1 - i / n) + d * i / n) * j / rows)
                    kind = M.WASHING if m.role == M.ROLE_ID["cloth"] else M.CLOTH
                    with mesh.part("cloth", False), mesh.hung(kind, way, lambda p, under=M.below(a, b), share=spec.ART_CLOTH[name]: share * under(p)):
                        for i in range(n):
                            for j in range(rows):
                                mesh.quad(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1), m.albedo)


def art_marks():
    """The plants that the art of every area of spec.ART stands in its pots and on its walls (art.marks)."""
    return [m for area in spec.ART.values() for m in art.marks(ROOT / area["baked"])]


def art_triangles():
    """The triangles (n, 3, 3) that the art draws, on the island's axes: the faces a prop hangs on (world.objects)."""
    return np.concatenate([m.positions[m.indices] for _n, meshes, _ao in art_pieces() for m in meshes if m.role != M.ROLE_ID["grass"]])


def on_the_ramp(tris, normals, sky, colour, role, **more):
    """Triangles of one colour and role as a mesh of the art. `normals` and `sky` are of the corners, (n, 3, 3) and (n, 3); the sky a corner sees, 0 .. 1, is its place on the ramp from
    black to white (art.RAMP), which stands as the occlusion map of the piece. A corner that triangles share, equal in place, normal and sky to 1/1000, is stored once."""
    corners = np.concatenate([tris.reshape(-1, 3), normals.reshape(-1, 3), sky.reshape(-1, 1)], axis=1)
    corners, index = np.unique(np.round(corners, 3), axis=0, return_inverse=True)
    uv = np.stack([art.ramp_at(corners[:, 6]), np.full(len(corners), 0.5)], axis=1).astype(np.float32)
    return art.ArtMesh(corners[:, :3], corners[:, 3:6], uv, index.reshape(-1, 3).astype(np.uint32), colour, role, both=role == M.ROLE_ID["foliage"], mapped=True, **more)      # (a blade is seen from both sides)


def toned(tris, normals, tones, sky, colour):
    """Triangles of rock as art meshes, one for each tone (a part of `colour`), in even steps; `normals`: one for each triangle."""
    meshes, steps, normals = [], np.rint(tones / M.COLOUR_STEP), np.repeat(normals[:, None], 3, axis=1)
    for k in np.unique(steps):
        own = steps == k
        meshes.append(on_the_ramp(tris[own], normals[own], sky[own], tuple(float(c) * float(k) * M.COLOUR_STEP for c in colour), M.ROLE_ID["rock"]))
    return meshes


def rock_art(rock, H):
    """The loose rocks of the island as one piece of art (art.baked's): drawn from their outer side only, with the sky each corner sees (beds.as_drawn) as its place on a
    ramp from black to white (art.RAMP), which the occlusion map holds as the map of this piece: so the shade between rocks is drawn as the shade of the
    hand-made art is, in its three tones, and neither the town file nor the shader has a case of its own. Rejected: a tone for each triangle, because the
    shade then ends on the triangles' sides as a saw."""
    tris, normals, tones, sky = beds.as_drawn(rock, H)
    meshes = toned(tris, normals, tones, sky, M.P["rock"])
    RAMP_MAP.parent.mkdir(parents=True, exist_ok=True)
    png.write_grey(RAMP_MAP, art.RAMP)
    print("rock: %d rocks" % len(rock["at"]))
    return ("island rocks", meshes, RAMP_MAP)


def sculpted_art(rock):
    """The sculpted rock (parts/sculpted.py) as a piece of art without an occlusion map: its texture coordinates are places in its own maps (data/rock), so they stay as they are."""
    p = rock
    return ("sculpted rock", [art.ArtMesh(p.positions, p.normals, p.uvs, p.indices, hex_colour(L.ROCK["colour"]), M.ROLE_ID["sculpted"], both=False, mapped=True)], None)


def on_the_quay(t, blds, plan):
    """[(outline, height)] of what stands on the quay's floor, which its flags end at: the houses with their plinths, and the lowest treads of the stairs that come down to it."""
    x0, x1 = spec.QUAYSIDE['x']
    strip = box(x0 - 1.0, -29.0, x1 + 1.0, T.quay_face(11.0) + spec.QUAYSIDE['inland'] + 1.0)
    out = [(b['poly'].buffer(0.1, join_style='mitre'), b['eave']) for b in blds if b['poly'].intersects(strip)]
    for item in plan:
        if item[0] == 'flight':
            out += [(footprint(tr.a0, tr.b0, tr.a1, tr.b1).buffer(0.01, join_style='mitre'), tr.top) for tr in flights_.laid(plan, item, lambda x, y: T.surface(t['Hc'], x, y))
                    if footprint(tr.a0, tr.b0, tr.a1, tr.b1).intersects(strip)]
    return out


def gate_places():
    """[(how far the leaf of the sea gate is raised, the mask of the moments it is so in)] (spec.GATE_RAISED)."""
    raised = spec.GATE_RAISED
    return [(up, states_of("+".join(moment for moment in raised if raised[moment] == up))) for up in sorted(set(raised.values()))]


def tower_art():
    """The lime of the lighthouse as a piece of art on the ramp of shades, in the open everywhere, for its round normals (parts/lighthouse.py skin)."""
    tris, normals = lighthouse.lime()
    return ("lighthouse tower", [on_the_ramp(tris, normals, np.ones(tris.shape[:2]), lighthouse.LIME, M.ROLE_ID["stone"])], RAMP_MAP)


def stone_art(name, tris, normals, sky, family, tones, states=dlt.ALL_STATES):
    """What is drawn stone by stone (parts/flights.py the stairs, parts/quayside.py the quay) as one piece of art on the ramp of shades, as the rocks are: one mesh for each stone and tone."""
    meshes = []
    for f, tone in np.unique(np.stack([family, np.rint(tones / 0.05)], 1), axis=0):
        own = (family == f) & (np.rint(tones / 0.05) == tone)
        role, colour = list(L.STONES.values())[int(f)]
        meshes.append(on_the_ramp(tris[own], normals[own], sky[own], tuple(min(c * tone * 0.05, 1.0) for c in colour), M.ROLE_ID[role], states=states))
    return (name, meshes, RAMP_MAP)


def art_of(out, mats, made):
    """The art meshes of every area of spec.ART (docs/ARCHITECTURE.md, Hand-made art): drawn over what they replace, in the game's axes, and the town's one occlusion map, the
    maps of all their pieces packed together (town/art.py atlas), written to build/art/town_ao.dds for `dlt.write` to put beside the town file."""
    pieces = [(name, indoors.of_meshes([w for m in meshes for w in art.window_meshes(m, spec.WINDOWS["join"])]), ao) for name, meshes, ao in art_pieces()] + made     # one mesh a window; `made`: the rocks, the stairs and the quay (rock_art, stone_art)
    night = [lit for name, meshes, _ao in pieces for lit in art.night_glass(name, meshes)]      # in the order of atlas's meshes
    rows, meshes = art.atlas(pieces)
    kept = [m.role != M.ROLE_ID["grass"] for m in meshes]                    # the art's ground is terrain (art_ground)
    meshes = [m for m, k in zip(meshes, kept) if k]
    night = [n for n, k in zip(night, kept) if k]
    sides = [png.read_grey(ao).shape[0] for _n, _m, ao in pieces if ao is not None]
    if sides:
        wide, high, filled, mb = art.budget(sides)
        print("art: occlusion map %d x %d for %d pieces, %.0f%% filled, %.1f MB on the GPU (budget %d a side)" % (
            wide, high, len(sides), 100 * filled, mb, spec.ART_MAP["side"]))
    # one material for each role and colour, shared by every piece; the tones of the rocks finer, since a tone rounded in each channel is another hue (one rock pink, the next yellow)
    fine = [name in [p[0] for p in made] for name, own, _ao in pieces for m in own if m.role != M.ROLE_ID["grass"]]
    materials = [None] * len(meshes)
    for step, which in ((M.COLOUR_STEP, False), (M.COLOUR_STEP / 8, True)):
        at = [k for k, f in enumerate(fine) if f == which]
        for k, material in zip(at, mats.many([meshes[k].role for k in at], [meshes[k].albedo for k in at], step)):
            materials[k] = material
    materials = [mats.night_glass(m.albedo) if n else material for m, material, n in zip(meshes, materials, night)]
    for m, material in zip(meshes, materials):
        out.art.append((m.states, (dlt.ART_BOTH if m.both else 0) | (dlt.ART_MAPPED if m.mapped else 0), int(material), to_game(m.positions), to_game(m.normals), m.uvs,
                        m.indices[:, [0, 2, 1]]))          # the swap of y and z mirrors: a triangle wound the other way faces the same side
    if any(m.mapped for m in meshes):
        path = ROOT / "build" / "art" / dlt.ART_MAP
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(dds.file_of(rows))
        out.art_map = path
