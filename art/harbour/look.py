"""The art of the harbour (docs/ARCHITECTURE.md, Hand-made art): the houses of the quay row by the prototype (DESIGN 6.9, 6.12), the houses on arches over its lanes, the stair
of passage_w and the props of the quay. It began as the look test of the slice (the west end) and grew along the quay in the same way.

tools/art/export.py imports this file and runs build_art() into an empty scene; a piece is looked at in the game's own picture, not in Blender (DESIGN 6.9:
`tools/harbour.ps1 -Only hut -Shots`, docs/BUILD.md "Making a piece of the harbour").

Each house stands where the plan puts its building of the quay row (plan.py holds the plan's numbers, checked against the plan by test_art). Blender's
axes are the island's (town/area.py). The parts are the kit's (kit.py); this file chooses them and their numbers, one House for each building.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "map"))   # island.spec, island.solids (last: tools/map has a plan of its own)
import kit                  # noqa: E402  (the folder of this script is only on the path from here)
import plan                 # noqa: E402
import gate                 # noqa: E402
import hut                  # noqa: E402
import loft                 # noqa: E402
import office               # noqa: E402
import planhouse            # noqa: E402
import second               # noqa: E402
import studio               # noqa: E402
from island import spec     # noqa: E402

PAD = plan.QUAY_Z                  # the quay
D = 8.5                            # the depth of a building of the row (lots.terraces)
WIN_W = 0.92
WIN_H = 1.3                        # the window of a house on an arch
FALLEN_BALCONY = ("pier",)         # B: the houses whose balcony has fallen (the higher one of the row: the store's still hangs, so the two are read together)
REVEAL = 0.22                      # how far a window lies back in the wall
FRAME = 0.08                       # the flat frame round a window, of the wall's tone (6.12)
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed


class House:
    """One building of the row: where it stands (x0, x1 of lots.QUAY_ROW; the front-centre and turn of lots.quay_frame, plan.HOUSES[tag]), its floors, its
    colours and what is on it. Its wall, roof and trim (doors, shutters, sign, awning) are spec.QUAY_LOOK's (DESIGN 6.12); its roof is the plan's gable
    along the front (plan.HOUSES ridge, chimney). `ground` is 'shop' (one arch in the middle under an awning), 'store' (a wide arch of plank doors to one
    side and a small door) or 'studio' (the photo studio, studio.py). `vine`: where a bougainvillea climbs the front (u), `laundry`: the floor whose windows a line of washing hangs across."""

    def __init__(self, name, tag, ground_h, upper, win, ground, seed, balcony_floor=None, west_pad=0.0, vine=None, laundry=None):
        p = plan.HOUSES[tag]
        x0, x1, front_y, plan_eave = p["x0"], p["x1"], p["front_y"], p["eave"]
        self.name, self.tag, self.x0, self.x1 = name, tag, x0, x1
        self.vine, self.laundry = vine, laundry
        xm = (x0 + x1) / 2
        self.front = (xm, front_y)
        self.angle = math.atan(-0.007 * (xm - 11.0))           # square to the curve of the quay (lots.quay_frame)
        self.w = x1 - x0
        self.ground_h, self.upper = ground_h, upper
        self.storey = math.ceil((plan_eave - ground_h) / upper * 100) / 100       # the floors share what the plan's eave leaves over the ground floor
        self.h = ground_h + upper * self.storey                # the eave over the quay: the plan's or a hair over it, never under (lots.clear_roofs)
        self.sill, self.win_h = win                            # a window's sill over its floor and its height: they fit the storey with its band and cornice
        self.wash, self.tile, self.trim, self.shutters = planhouse.quay_look(tag)
        self.ground, self.seed = ground, seed
        self.balcony_floor = balcony_floor                     # the floor whose windows are doors onto one balcony across the front
        self.west_pad = west_pad                               # how far the wall runs on to the west, into the shared wall with the next house
        self.kind, self.along, self.d, self.over = "gable", True, D, spec.PLAIN["roof"]["over"]      # the roof as planhouse draws it (gable_along, dormer)
        self.eave, self.ridge, self.chimney = self.h, p["ridge"], p["chimney"]
        self.u0, self.u1 = -self.w / 2 - west_pad, self.w / 2           # the wall from end to end, the shared wall with it
        self.joined = {-1: 0.0, 1: 0.0}                        # to what height each end is a wall shared with the next house (set by join); 0: free
        self.frame = Matrix.Translation((*self.front, PAD)) @ Matrix.Rotation(self.angle, 4, "Z")


# A house's storey is what the plan's eave (plan.HOUSES) leaves over its ground floor: under that eave a body could step from the slope behind onto the
# roof, so the modelled eave is the plan's or a hair over it. West to east: the photo studio of the west end, the boat store, the cafe by the pier, the boat store
# by the slipway. Their colours are spec.QUAY_LOOK's.
HOUSES = [
    House("west", "quay_west", 3.7, 4, (0.80, 1.50), "studio", 17, vine=2.5, laundry=2),
    House("store", "quay_store", 4.0, 3, (0.72, 1.40), "store", 23, balcony_floor=0, west_pad=0.5),
    House("pier", "quay_pier", 3.7, 2, (0.80, 1.45), "shop", 29, balcony_floor=1),
    House("east", "quay_east", 3.6, 1, (0.80, 1.40), "store", 37, vine=0.95),
]
STEP_RISE = 0.17                   # a step of the stair of passage_w (its run is the plan's: the treads lie on the way's slope)


class Arch:
    """A house on an arch over a lane from the quay (plan.ARCHES): its frame (front-centre, along the row), the half width of its block (into the houses
    each side), the arch, its top, the eaves of its neighbours west (-1) and east (+1), its wall and roof (spec.QUAY_LOOK) and the moment it stands in."""

    def __init__(self, way, seed):
        p = plan.ARCHES[way]
        self.way, self.seed = way, seed
        self.wash, self.tile, _trim, _shutters = planhouse.quay_look(way)
        self.o, self.t, self.gap, self.spring, self.top = p["o"], p["t"], p["gap"], p["spring"], p["top"]
        self.eaves = {-1: p["eaves"][0], 1: p["eaves"][1]}
        self.moment = "A" if p["a_only"] else "AB"
        self.r, self.d = p["gap"] / 2, plan.ARCH_DEPTH
        self.hw = {-1: self.r + p["sides"][0], 1: self.r + p["sides"][1]}                        # west and east of the middle: a pier over a lower house
        self.frame = Matrix.Translation((*self.o, 0.0)) @ Matrix.Rotation(math.atan2(self.t[1], self.t[0]), 4, "Z")


ARCHES = [Arch("passage_w", 31), Arch("seastair", 43), Arch("eaststair", 47)]


def join(west, east):
    """Two houses of the row wall to wall: the shared wall is shared as high as the lower of them; above it the taller one has a free corner."""
    west.joined[1] = east.joined[-1] = min(west.h, east.h)


join(HOUSES[0], HOUSES[1])
HOUSES[1].joined[1] = ARCHES[0].top - PAD                  # the houses on the arches stand against the store's east end, the cafe's east end and the east
HOUSES[2].joined[1] = ARCHES[1].top - PAD                  # store's west end
HOUSES[3].joined[-1] = ARCHES[2].top - PAD

# the palette and the fading of B are the kit's (kit.py), shared by every area
from kit import (PAINT, BARE_LIME, DOOR, GLASS, STONE, ROPE, LAMP_GLASS, CRATE, CRATE_B, NET, FLOAT, BENCH, STEP, STEP_NOSE,  # noqa: E402
                 TILE, TILE_DARK, IRON, IRON_GREY, POT, CLOTHS, faded)
STORM = spec.ART["harbour"]["storm"]  # B: the storm's line over the quay, the harbour's (the same night, the same sea)


def materials():
    """The materials the houses share; each house adds its own wash and base (house_materials)."""
    M = dict(paint=kit.flat("paint", PAINT), casing=kit.flat("casing", PAINT), door=kit.flat("door", DOOR),
             glass=kit.flat("glass", GLASS), stone=kit.flat("stone", STONE), tile=kit.flat("tile", TILE),
             tile_b=kit.flat("tile_b", TILE_DARK), roof_under=kit.flat("roof_under", TILE_DARK, both=True), pot=kit.flat("pot", POT),
             iron=kit.flat("iron", IRON), iron_grey=kit.flat("iron_grey", IRON_GREY),
             step=kit.flat("step", STEP), step_nose=kit.flat("step_nose", STEP_NOSE),
             rope=kit.flat("rope", ROPE), lamp_glass=kit.flat("lamp_glass", LAMP_GLASS), crate=kit.flat("crate", CRATE),
             crate_b=kit.flat("crate_b", CRATE_B), net=kit.flat("net", NET), float=kit.flat("float", FLOAT), bench=kit.flat("bench", BENCH),
             void=kit.flat("glass_void", kit.VOID),
             base_tide=kit.flat("base_tide", second.TIDE_MARK))
    for name, colour in CLOTHS.items():
        M[name] = kit.flat(name, colour, both=True)
    return M


def house_materials(M, house, moment="A"):
    """A house's own (6.12): its wash, the tone of its trim a step lighter (painted as the wall: wash_), its one contrast of hue for the doors, shutters,
    sign and awning (the palette's role trim), the mouldings of the plain houses (planhouse.mouldings) and its roof of spec.QUAY_LOOK with a lighter ridge."""
    def of(colour):
        return colour if moment == "A" else faded(colour)
    key = "%s_%s" % (house.tag, moment)
    return dict(M, wash=kit.flat("wash_" + key, of(house.wash)), tone=kit.flat("wash_tone_" + key, kit.lighter(of(house.wash))),
                trim=kit.flat("trim_" + key, of(house.trim)), awning=kit.flat("trim_awning_" + key, of(house.trim), both=True),
                roof=kit.flat("tile_" + key, of(house.tile)), ridge=kit.flat("tile_ridge_" + key, kit.lighter(of(house.tile), 0.2)),
                roof_under=kit.flat("roof_under_row", kit.ROOF_UNDER, both=True), **planhouse.mouldings(key, house.wash, moment))


# ---------------------------------------------------------------------------------------------------- the openings of a front
def openings(house, rng):
    """Where the windows, the arch and the door of a front are: windows (x, z, w, h, floor), arches (centre, width, springing), doors (centre, width, height)."""
    bays = 2
    xs = [house.w * (k + 0.5) / bays - house.w / 2 for k in range(bays)]
    windows = []
    for f in range(house.upper):
        floor = house.ground_h + f * house.storey
        for x in xs:
            jx, jz = rng.uniform(-JITTER, JITTER), rng.uniform(-JITTER, JITTER)
            if f == house.balcony_floor:                                         # a door onto the balcony: from the floor up
                windows.append((x + jx, floor + 0.05, WIN_W, house.win_h + house.sill - 0.1, f))
            else:
                windows.append((x + jx, floor + house.sill + jz, WIN_W, house.win_h, f))
    if house.ground == "shop":
        return windows, [(0.0, 2.7, 1.9)], []
    if house.ground == "studio":
        return windows, [], [studio.door()]
    return windows, [(-house.w / 2 + 1.75, 3.0, 2.15)], [(house.w / 2 - 0.85, 0.9, 2.3)]


def end_frame(house):
    """The frame of a house's east end in the house's own: u along it seen from outside, v into the house."""
    return Matrix.Translation((house.u1, D / 2, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")


def end_windows(house):
    """(u, z) of each window in the free east end of a house (spec.PLAIN["free_ends"])."""
    return [(u, house.ground_h + f * house.storey + house.sill) for u, f in spec.PLAIN["free_ends"].get(house.tag, dict(window=()))["window"]]


def free_end(Mm, house, moment, rng):
    """The free east end of a house (spec.PLAIN["free_ends"], kit.free_end) with its windows."""
    end = spec.PLAIN["free_ends"][house.tag]
    key = "%s_%s" % (house.tag, moment)
    b = kit.Builder(house.frame @ end_frame(house))
    kit.free_end(b, dict(Mm, **kit.end_materials(key, house.wash if moment == "A" else faded(house.wash))), -D / 2, D / 2, end, rng)
    for u, z in end_windows(house):
        planhouse.window(b, Mm, u, z, WIN_W, house.win_h, ("open" if moment == "A" else "shut") if house.shutters else None, rng, box=moment == "A")
    b.objects("%s_end_%s" % (house.name, moment), moment=moment)


def body(M, house, windows, arches, doors, moment):
    """The walls of a house as one block with its windows, arches and doors cut."""
    cuts = [(Matrix.Translation((x, (REVEAL - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((w, REVEAL + 0.5, h, 1)), 0.0) for (x, z, w, h, _f) in windows]
    for (cu, w, spring) in arches:
        cuts += kit.arch_cuts(cu, w, spring, -0.5, -0.5, 0.5)
    if house.ground == "studio":
        cuts += studio.cuts()
    else:
        cuts += [(Matrix.Translation((cu, 0.1, (h - 0.5) / 2)) @ Matrix.Diagonal((w, 0.6, h + 0.5, 1)), 0.0) for (cu, w, h) in doors]
    fm = end_frame(house)
    for u, z in end_windows(house):
        cuts.append((fm @ Matrix.Translation((u, (REVEAL - 0.5) / 2, z + house.win_h / 2)) @ Matrix.Diagonal((WIN_W, REVEAL + 0.5, house.win_h, 1)), 0.0))
    kit.cut_block("%s_body_%s" % (house.name, moment), M["wash"], house.frame, house.u0, house.u1, 0.0, D, -0.6, house.h, cuts, moment=moment)


def shop_front(b, M, house, arches, rng, moment="A"):
    """The arch of a shop: its doors of panels at the back, an awning of one colour over it (the house's trim, no stripes: 6.12) and a lamp beside it. In
    B the cloth is gone: its iron arms stay."""
    cu, w, spring = arches[0]
    r = w / 2
    g = house.ground_h
    b.box(M["trim"], cu - r, cu + r, 0.42, 0.48, 0.0, spring + r)
    b.box(M["tone"], cu - 0.03, cu + 0.03, 0.38, 0.42, 0.0, spring)
    for s in (-1, 1):                                                                               # two leaves of three raised panels each
        u0, u1 = (cu + 0.12, cu + r - 0.12) if s > 0 else (cu - r + 0.12, cu - 0.12)
        for z0, z1 in ((0.15, 0.75), (0.9, 1.5), (1.65, spring - 0.1)):
            b.box(M["trim"], u0, u1, 0.37, 0.42, z0, z1)
        b.sphere(M["iron"], (cu + s * 0.1, 0.36, 1.05), 0.035)
    kit.arch_ring(b, dict(M, paint=M["tone"]), cu, w, spring, rng)
    b.box(M["stone"], -house.w / 2 + 0.35, -house.w / 2 + 0.85, -0.03, 0.0, 1.55, 1.85)            # a plaque by the arch
    aw0, aw1 = g - 0.25, g - 0.85
    for k in range(10 if moment == "A" else 0):                                                     # the awning, a little bellied
        t0, t1 = k / 10, (k + 1) / 10
        sag0, sag1 = 0.06 * math.sin(math.pi * t0), 0.06 * math.sin(math.pi * t1)
        b.quad(M["awning"], [(cu - r - 0.3, -1.5 * t0, aw0 + (aw1 - aw0) * t0 - sag0), (cu + r + 0.3, -1.5 * t0, aw0 + (aw1 - aw0) * t0 - sag0),
                             (cu + r + 0.3, -1.5 * t1, aw0 + (aw1 - aw0) * t1 - sag1), (cu - r - 0.3, -1.5 * t1, aw0 + (aw1 - aw0) * t1 - sag1)])
    if moment == "A":                                                                               # its valance, a plain hem
        b.quad(M["awning"], [(cu - r - 0.3, -1.5, aw1), (cu + r + 0.3, -1.5, aw1), (cu + r + 0.3, -1.5, aw1 - 0.2), (cu - r - 0.3, -1.5, aw1 - 0.2)])
    for s in (-1, 1):
        b.tube(M["iron"], (cu + s * (r + 0.3), -1.5, aw1), (cu + s * (r + 0.3), 0.0, aw0 + 0.1), 0.012, n=5)
    kit.wall_lamp(b, M, house.w / 2 - 0.6, g)


def store_front(b, M, house, arches, doors, rng, moment="A"):
    """The boat store: plank doors of the trim at the back of a wide arch, a stone sill for the slip of the boats, a small door with a stone frame, pots
    beside it and a board of the trim over the arch."""
    cu, w, spring = arches[0]
    r = w / 2
    kit.plank_doors(b, M, M["trim"], cu - r, cu + r, 0.40, 0.0, spring + r, rng)
    kit.arch_ring(b, dict(M, paint=M["tone"]), cu, w, spring, rng)
    b.box(M["stone"], cu - r - 0.1, cu + r + 0.1, -0.25, 0.4, -0.05, 0.04)
    du, dw, dh = doors[0]
    b.box(M["trim"], du - dw / 2, du + dw / 2, 0.34, 0.40, 0.0, dh)
    for z0, z1 in ((0.2, 1.0), (1.15, dh - 0.15)):
        b.box(M["trim"], du - dw / 2 + 0.1, du + dw / 2 - 0.1, 0.31, 0.34, z0, z1)
    for (u0, u1, z0, z1) in ((du - dw / 2 - 0.16, du - dw / 2, 0.0, dh + 0.16), (du + dw / 2, du + dw / 2 + 0.16, 0.0, dh + 0.16),
                             (du - dw / 2, du + dw / 2, dh, dh + 0.16)):
        b.box(M["stone"], u0, u1, -0.04, 0.0, z0, z1)
    b.box(M["stone"], du - dw / 2 - 0.1, du + dw / 2 + 0.1, -0.30, 0.1, -0.05, 0.12)               # a step
    if moment == "A":
        kit.potted(b, M, du - dw / 2 - 0.45, -0.35, 0.0, 0.24, "shrub")
        kit.potted(b, M, du + dw / 2 + 0.35, -0.3, 0.0, 0.18)
    b.box(M["trim"], cu - r - 0.2, cu + r + 0.2, -0.02, 0.0, spring + r + 0.45, spring + r + 0.85)    # a board over the arch, for the store's name
    kit.wall_lamp(b, M, cu + r + 0.5, house.ground_h)


def bands(b, M, house, gaps):
    """The mouldings of a front (6.12, spec.PLAIN), from end to end of the wall (up to the next house's wall, so that the row reads as one mass): the light
    stone base course, a string course at each floor, quoins only where a corner is free (on a shared wall none, or only above the lower neighbour's
    eave), and a cornice over the painted shadow under the eave. `gaps`: its arches and doors (from, to, the sill, the head), where the base course ends."""
    P = spec.PLAIN
    B, C, Q = P["base"], P["course"], P["quoin"]
    u0, u1, h = house.u0, house.u1, house.h
    kit.base_course(b, M["base"], u0, u1, B["out"], -0.3, B["h"], gaps)
    for f in range(house.upper):
        z = house.ground_h + f * house.storey
        b.box(M["course"], u0, u1, -C["out"], 0.0, z - C["h"] / 2, z + C["h"] / 2)
    for s, edge in ((-1, u0), (1, u1)):
        z, k = max(B["h"], house.joined[s]) + Q["gap"], 0
        while z + Q["h"] < h - 0.3:                                                                 # long and short in turn
            reach = Q["long"] if k % 2 == 0 else Q["short"]
            b.box(M["quoin"], min(edge, edge - s * reach), max(edge, edge - s * reach), -Q["out"], 0.0, z, z + Q["h"])
            z += Q["h"] + Q["gap"]
            k += 1
    b.box(M["eave"], u0, u1, -0.004, 0.0, h - P["eave"]["h"], h)
    kit.cornice(b, dict(M, paint=M["cornice"]), u1 - u0 + 0.02, h, steps=P["cornice"], centre=(u0 + u1) / 2)


def build_house(M, house):
    """A house of the row in both moments. B (twelve years after the storm, the house shut): the wash and the trim faded, the storm's line along the base,
    the shutters shut or gone, no flowers, no vine, no laundry, the awning's cloth gone. The same rng draws the same openings in both."""
    for moment in ("A", "B"):
        rng = random.Random(house.seed)
        Mm = house_materials(M, house, moment)
        b = kit.Builder(house.frame)
        windows, arches, doors = openings(house, rng)
        body(Mm, house, windows, arches, doors, moment)
        for k, (x, z, w, h, f) in enumerate(windows):
            if moment == "A":
                state, box, void = ("shut" if (k + house.seed) % 5 == 3 else "open"), (f == 0 or k == 5) and f != house.balcony_floor, False
            else:                                                                # B: a third of the leaves gone (half of those holes without glass), some hanging
                n = (k + house.seed) % 6
                state, box, void = (None if n in (0, 3) else "hang" if n == 4 else "shut"), False, n == 0
            planhouse.window(b, Mm, x, z, w, h, state if house.shutters else None, rng, box=box, void=void)
        worn = kit.weather_materials(house.name, faded(house.wash)) if moment == "B" else None
        if moment == "B":                                                        # what twelve winters left on the front (kit.WEATHER)
            kit.weather(b, worn, [wn[:4] for wn in windows],
                        [(cu, 0.0, w, top + w / 2) for (cu, w, top) in arches] + [(u, 0.0, w, h) for (u, w, h) in doors],
                        -house.w / 2, house.w / 2, 0.0, STORM, random.Random(house.seed + 7))
        if house.balcony_floor is not None:
            bu0, bu1, bz = -house.w / 2 + 0.35, house.w / 2 - 0.35, house.ground_h + house.balcony_floor * house.storey
            if moment == "B" and house.name in FALLEN_BALCONY:                   # its iron went (rust): it lies under where it hung, against the shut shop
                kit.balcony_fallen(b, Mm, worn, bu0, bu1, bz, (bu0 + 0.3, bu0 + 2.9), 0.0, random.Random(house.seed + 11))
            else:
                kit.balcony(b, Mm, bu0, bu1, bz, pots=moment == "A")
        if house.ground == "shop":
            shop_front(b, Mm, house, arches, rng, moment)
        elif house.ground == "studio":
            kit.wall_lamp(b, Mm, house.w / 2 - 0.6, house.ground_h)              # the rest of its front is a piece of its own (studio.py)
        else:
            store_front(b, Mm, house, arches, doors, rng, moment)
        bands(b, Mm, house, [(u - w / 2, u + w / 2, 0.0, top) for u, w, top in arches + doors])
        if house.tag in spec.PLAIN["free_ends"]:
            free_end(Mm, house, moment, random.Random(house.seed + 13))
        if moment == "B":
            b.box(Mm["base_tide"], house.u0, house.u1, -0.034, -0.03, 0.9, STORM)                            # the storm's line, darker under it
        h = house.h
        planhouse.gable_along(b, Mm, house)                                     # the plan's gable along the front, its chimney, a dormer over the front
        planhouse.chimney(b, Mm, house)
        planhouse.dormer(b, Mm, house, 0.0)
        if house.joined[-1]:
            kit.downpipe(b, Mm, house.u0 + 0.06, h)                                                   # on the line of the shared wall: it hides the joint
        else:
            kit.downpipe(b, Mm, -house.w / 2 + 0.12, h)
        if moment == "A" and house.vine is not None:
            b.plant("bougainvillea", house.vine, 0.0, 0.0, (house.ground_h + 0.65) / 4.9)                          # its crest under the sills of the first floor
        if moment == "A" and house.laundry is not None:
            kit.laundry(b, Mm, -house.w / 2 + 0.4, house.w / 2 - 0.4, house.ground_h + house.laundry * house.storey - 0.25, rng, list(CLOTHS))
        b.objects("%s_%s" % (house.name, moment), moment=moment)


def crown_line(A, side):
    """Whether the string course over the crown of an arch runs over the pier on that side: it does where the neighbour's eave is under it."""
    return A.eaves[side] < A.spring + A.r + 0.32


def arch_roof(b, M, A):
    """The plan's roof over a house on an arch (procida.arch_roof, DESIGN 6.12): a gable whose ridge runs from the front into the hill over the middle of
    the block, each slope at the middle of spec.PLAIN roof pitch from the eave where the neighbours' walls meet it, reaching PLAIN roof over past the
    front and the back; a lighter cap along the ridge, the gables of the wall under it. Returns the ridge's middle (u) and its rise over the top."""
    R = spec.PLAIN["roof"]
    u0, u1, d, h, over = -A.hw[-1], A.hw[1], A.d, A.top, R["over"]
    um = (u0 + u1) / 2
    rise = (u1 - u0) / 2 * math.tan(math.radians(sum(R["pitch"]) / 2))
    planhouse.slab(b, M, [(u0, d + over, h), (u0, -over, h), (um, -over, h + rise), (um, d + over, h + rise)])
    planhouse.slab(b, M, [(u1, -over, h), (u1, d + over, h), (um, d + over, h + rise), (um, -over, h + rise)])
    b.box(M["ridge"], um - 0.12, um + 0.12, -over - 0.05, d + over + 0.05, h + rise + 0.04, h + rise + 0.18)
    for v, s in ((0.0, 1), (d, -1)):
        pts = [(u0, v, h), (u1, v, h), (um, v, h + rise)]
        b.quad(M["wash"], pts if s > 0 else pts[::-1])                     # in this order the front's gable looks out (-v)
    return um, rise


def build_arch(M, A):
    """A house on an arch over a lane (DESIGN 6.12): a block between its neighbours, the barrel vault through it, a ring of the wall's tone and jambs of
    stone, the mouldings of the plain houses (a light base course, a string course over the crown, quoins on a corner that stands free over a lower
    neighbour, a cornice under the gable), a window of white panes over the crown or in the gable, the plan's pitched roof (arch_roof) and a lantern hung
    in the vault. On a side whose neighbour is lower than the crown the block stands out over that roof as a pier (plan.ARCHES sides), from the
    neighbour's eave up, so it never lies in the plane of the neighbour's front. Heights over the sea (its frame is at 0)."""
    P = spec.PLAIN
    rng = random.Random(A.seed)
    key = A.way + "_A"
    M = dict(M, wash=kit.flat("wash_" + key, A.wash), tone=kit.flat("wash_tone_" + key, kit.lighter(A.wash)),
             roof=kit.flat("tile_" + key, A.tile), ridge=kit.flat("tile_ridge_" + key, kit.lighter(A.tile, 0.2)),
             roof_under=kit.flat("roof_under_row", kit.ROOF_UNDER, both=True), **planhouse.mouldings(key, A.wash, "A"))
    tone = M["tone"]
    (w, hw), r, d, spring, top = (A.hw[-1], A.hw[1]), A.r, A.d, A.spring, A.top
    inner = r + plan.ARCH_OVERLAP                                                                      # the block between the neighbours' walls
    crown = spring + r
    over_crown = crown + 0.5 + 0.25 + WIN_H <= top - 0.3                                               # room for a window between the string course and the cornice
    win = (0.0, crown + 0.75, WIN_W, WIN_H) if over_crown else None
    cuts = kit.arch_cuts(0.0, A.gap, spring, plan.ARCH_ZBOT - 0.5, -0.5, d + 0.5)
    if win:
        cuts.append((Matrix.Translation((win[0], (REVEAL - 0.5) / 2, win[1] + win[3] / 2)) @ Matrix.Diagonal((win[2], REVEAL + 0.5, win[3], 1)), 0.0))
    kit.cut_block(A.way + "_body", M["wash"], A.frame, -inner, inner, 0.0, d, plan.ARCH_ZBOT, top, cuts, moment=A.moment)
    b = kit.Builder(A.frame)
    for side in (-1, 1):                                                                               # the piers over a lower neighbour's roof
        if A.hw[side] > inner + 0.01:
            u0, u1 = sorted((side * inner, side * A.hw[side]))
            b.box(M["wash"], u0, u1, -0.03, d, A.eaves[side], top)             # a hair proud of the front, over a walked roof's parapet
    wide = {side: A.hw[side] if crown_line(A, side) else inner for side in (-1, 1)}
    foot = PAD                                                                                         # the arch opens on the quay
    kit.arch_ring(b, dict(M, paint=tone), 0.0, A.gap, spring, rng, foot=foot + 1.2)
    for s_ in (-1, 1):                                                                                 # the jambs' foot of stone, where the lane wears them
        b.box(M["stone"], s_ * r - (0.3 if s_ > 0 else 0), s_ * r + (0.3 if s_ < 0 else 0), -0.03, 0.0, foot - 0.2, foot + 1.2)
    B, C, Q = P["base"], P["course"], P["quoin"]
    kit.base_course(b, M["base"], -inner, inner, B["out"], plan.ARCH_ZBOT, foot + B["h"], [(-r, r, plan.ARCH_ZBOT, crown)])
    if crown + 0.5 < top - 0.15:
        b.box(M["course"], -wide[-1], wide[1], -C["out"], 0.0, crown + 0.32, crown + 0.32 + C["h"])     # a string course over the crown, where there is room
    for side in (-1, 1):
        z, k = A.eaves[side] + Q["gap"], 0
        while z + Q["h"] < top - 0.3:                                                                  # quoins on a corner over a lower neighbour
            reach = Q["long"] if k % 2 == 0 else Q["short"]
            edge = side * A.hw[side]
            b.box(M["quoin"], min(edge, edge - side * reach), max(edge, edge - side * reach), -Q["out"], 0.0, z, z + Q["h"])
            z += Q["h"] + Q["gap"]
            k += 1
    kit.cornice(b, dict(M, paint=M["cornice"]), w + hw, top, steps=P["cornice"][:2], centre=(hw - w) / 2)
    um, rise = arch_roof(b, M, A)
    if win is None and rise > 1.5:                                                      # the window in the gable instead, under its ridge
        gw, gh = WIN_W, min(WIN_H, rise - 0.8)
        win = (um, top + 0.3, gw, gh)                                                                  # the gable is a face over the block: its window stands on it
    if win:
        u, z, ww, wh = win
        if over_crown:
            planhouse.window(b, M, u, z, ww, wh, None, rng)
        else:
            planhouse.panes(b, M, u, z, ww, wh, -0.08)
            b.box(M["sill"], u - ww / 2 - 0.1, u + ww / 2 + 0.1, -0.18, 0.0, z - 0.08, z)
    b.tube(M["iron"], (0.0, d / 2, crown - 0.02), (0.0, d / 2, crown - 0.6), 0.012, n=4)               # a lantern hung from the crown of the vault
    b.tube(M["iron"], (0.0, d / 2, crown - 1.0), (0.0, d / 2, crown - 0.6), 0.16, n=6, r2=0.1)
    b.sphere(M["paint"], (0.0, d / 2, crown - 0.9), 0.1)
    b.objects(A.way, moment=A.moment)


def passage_frame():
    """The frame of passage_w (spec.PASSAGE_W): at its foot, +y up the stair (square to the row), +x across it; and the length of its run."""
    (fx, fy), (tx, ty) = spec.PASSAGE_W["foot"], spec.PASSAGE_W["top"]
    run = math.hypot(tx - fx, ty - fy)
    return Matrix.Translation((fx, fy, 0.0)) @ Matrix.Rotation(math.atan2(-(tx - fx), ty - fy), 4, "Z"), run


def build_passage(M):
    """The stair of passage_w from the quay to the lower lane: stone steps on the line of the plan's way, their treads on its slope (the way's collision
    stays the plan's ramp; a step's nose stands half a rise over it), a worn middle, and an iron rail on the store's side."""
    P = plan.PASSAGE
    rng = random.Random(41)
    frame, run = passage_frame()
    n = math.ceil((P["z1"] - P["z0"]) / STEP_RISE)
    b = kit.Builder(frame)                                                                             # u across the stair, v up it from its foot
    x0, x1 = -P["width"] / 2, P["width"] / 2
    for k in range(n):
        ya, yb = run * k / n, run * (k + 1) / n
        z = P["z0"] + (P["z1"] - P["z0"]) * (k + 0.5) / n + 0.02                                      # the tread 2 cm over the slope at its middle (blocks.stair_dressing)
        jitter = rng.uniform(-0.012, 0.012)
        b.box(M["step"], x0, x1, ya - 0.03, yb, z - 0.45, z + jitter)
        b.box(M["step_nose"], x0, x1, ya - 0.05, ya + 0.02, z - 0.06 + jitter, z + 0.01 + jitter)
    for k in sorted(set(range(0, n, 2)) | {n}):                                                        # the rail: posts and a bar along the slope, a post under its
        y = run * k / n                                                                                # top end too (the bar ran on past the last one)
        z = P["z0"] + (P["z1"] - P["z0"]) * k / n
        b.tube(M["iron"], (x0 + 0.12, y, z), (x0 + 0.12, y, z + 0.95), 0.018, n=5)
    b.tube(M["iron"], (x0 + 0.12, 0.0, P["z0"] + 0.95), (x0 + 0.12, run, P["z1"] + 0.95), 0.025, n=6)
    b.objects("passage", moment="A")                       # passage_w is open in A only (ways.py)


def in_front(house, u, out):
    """(x, y) of the point `u` along a house's front and `out` metres out from it, and the house's turn."""
    c, sn = math.cos(house.angle), math.sin(house.angle)
    return house.front[0] + c * u + sn * out, house.front[1] + sn * u - c * out


ROPED = (12.5, 32.0)               # the bollards with a line down to the water; those that hold a boat have its ropes from the island (spec.BERTHS)
COILED = (-20.0, 6.0, 38.5)        # a coil of rope beside these


def quay_props():
    """Where the props of the quay stand: (kind, x, y, extra). The bollards and the lamps are the plan's; the rest stands within 1.5 m of a front, out of
    the way along the quay."""
    west, store, pier, east = HOUSES
    out = [("bollard", x, plan.quay_face(x) + plan.BOLLARD_IN, None) for x in plan.BOLLARDS]
    out += [("lamp", x, plan.quay_face(x) + plan.LAMP_IN, None) for x in plan.LAMPS]
    out.append(("bench",) + in_front(west, 1.17, 0.35) + ((west.angle, 1.1),))                           # under the studio's curtained window
    out.append(("crates",) + in_front(store, -2.25, 0.55) + (store.angle,))
    out.append(("net",) + in_front(store, -0.35, 1.0) + (None,))
    out.append(("bench",) + in_front(pier, 1.72, 0.35) + ((pier.angle, 1.05),))                         # between the shop's arch and the bank beside the sea stair
    out.append(("crates",) + in_front(east, 2.3, 0.55) + (east.angle,))
    out.append(("net",) + in_front(east, 0.9, 1.1) + (None,))
    return out


def build_quay(M):
    """The props of the quay along the row: the bollards (a line from two of them to the water, a coil of rope by three) and the lamps, in both
    moments as the plan's are; benches against the shop and the cafe, fish crates and heaps of net
    before the two boat stores, in A only (the living past)."""
    rng = random.Random(53)
    both, past = kit.Builder(Matrix.Identity(4)), kit.Builder(Matrix.Identity(4))
    z = PAD
    for kind, x, y, extra in quay_props():
        if kind == "bollard":
            kit.bollard(both, M, x, y, z, rope=(-math.pi / 2 - 0.25) if x in ROPED else None)
            if x in COILED:
                kit.coil(past, M, x + 0.75, y + 0.35, z)
        elif kind == "lamp":
            kit.quay_lamp(both, M, x, y, z, plan.LAMP_H)
        elif kind == "bench":
            kit.bench(past, M, x, y, z, *extra)
        elif kind == "crates":
            kit.crates(past, M, x, y, z, extra, rng, n=5)
        elif kind == "net":
            kit.net_heap(past, M, x, y, z, rng)
    both.objects("quay")
    past.objects("quay_a", smooth=("net", "float"), moment="A")


# The pieces of the slice: tools/art/export.py writes each into a file of its own with its own occlusion map, and bakes only those it is asked for
# (--only), so a change to one building bakes that building. Every piece stands in the scene while one is baked: they occlude each other.
PIECES = ("row", "studio", "lanes", "quay", "second", "office", "gate", "hut", "loft")


def build_art():
    """Every piece of the slice, into the open scene (tools/art/export.py calls this for the game); each object carries the name of its piece."""
    M = materials()

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    piece("row", lambda: [build_house(M, house) for house in HOUSES])
    piece("studio", lambda: studio.build(M, HOUSES[0]))
    piece("lanes", lambda: ([build_arch(M, arch) for arch in ARCHES], build_passage(M)))
    piece("quay", lambda: build_quay(M))
    piece("second", lambda: second.build(M, REVEAL, WIN_W))
    piece("office", lambda: office.build(second.materials(M), REVEAL, FRAME))
    piece("gate", lambda: gate.build(M))
    piece("hut", lambda: hut.build(second.materials(M), REVEAL, FRAME))
    piece("loft", lambda: loft.build(M))

