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
import second               # noqa: E402
from island import spec     # noqa: E402

PAD = plan.QUAY_Z                  # the quay
D = 8.5                            # the depth of a building of the row (lots.terraces)
PITCH = math.radians(20.0)
OVERHANG = 0.55                    # the eave, front and back
WIN_W = 0.92
FALLEN_BALCONY = ("pier",)         # B: the houses whose balcony has fallen (the higher one of the row: the store's still hangs, so the two are read together)
REVEAL = 0.22                      # how far a window lies back in the wall
FRAME = 0.08                       # the flat frame round a window, of the wall's tone (6.12)
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed


class House:
    """One building of the row: where it stands (x0, x1 of lots.QUAY_ROW; the front-centre and turn of lots.quay_frame, plan.HOUSES[tag]), its floors, its
    colours and what is on it. `wash` is the wall, `trim` its one contrast of hue (doors, shutters, sign, awning: DESIGN 6.12). `ground` is 'shop' (one
    arch in the middle under an awning) or 'store' (a wide arch of plank doors to one side and a small door). `vine`: where a bougainvillea climbs the
    front (u), `laundry`: the floor whose windows a line of washing hangs across."""

    def __init__(self, name, tag, ground_h, upper, win, wash, trim, ground, seed, balcony_floor=None, west_pad=0.0, chimney_u=1.0, vine=None, laundry=None):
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
        self.wash, self.trim, self.ground, self.seed = wash, trim, ground, seed
        self.balcony_floor = balcony_floor                     # the floor whose windows are doors onto one balcony across the front
        self.west_pad = west_pad                               # how far the wall runs on to the west, into the shared wall with the next house
        self.chimney_u = chimney_u
        self.u0, self.u1 = -self.w / 2 - west_pad, self.w / 2           # the wall from end to end, the shared wall with it
        self.joined = {-1: 0.0, 1: 0.0}                        # to what height each end is a wall shared with the next house (set by join); 0: free
        self.frame = Matrix.Translation((*self.front, PAD)) @ Matrix.Rotation(self.angle, 4, "Z")


# A house's storey is what the plan's eave (plan.HOUSES) leaves over its ground floor: under that eave a body could jump from the slope behind onto the
# roof, so the modelled eave is the plan's or a hair over it. West to east: the shop of the west end, the boat store, the cafe by the pier, the boat store
# by the slipway. Neighbours are told apart by value more than by hue (the palette pulls the hues together, 6.10). Each trim lies across the wheel from its
# wall (a cool grey blue, sage or teal on a warm wall, a rust on the cool one) and about 0.2 under it in value, so it reads at the eye and not from afar.
HOUSES = [
    House("west", "quay_west", 3.7, 4, (0.80, 1.50), (0.94, 0.83, 0.58), (0.52, 0.63, 0.72), "shop", 17, vine=2.5, laundry=2),
    House("store", "quay_store", 4.0, 3, (0.72, 1.40), (0.80, 0.47, 0.42), (0.36, 0.44, 0.36), "store", 23, balcony_floor=0, west_pad=0.5, chimney_u=-1.2),
    House("pier", "quay_pier", 3.7, 2, (0.80, 1.45), (0.66, 0.77, 0.84), (0.64, 0.46, 0.40), "shop", 29, balcony_floor=1, chimney_u=-1.4),
    House("east", "quay_east", 3.6, 1, (0.80, 1.40), (0.92, 0.70, 0.62), (0.36, 0.58, 0.56), "store", 37, vine=0.95, chimney_u=1.6),
]
STEP_RISE = 0.17                   # a step of the stair of passage_w (its run is the plan's: the treads lie on the way's slope)


class Arch:
    """A house on an arch over a lane from the quay (plan.ARCHES): its frame (front-centre, along the row), the half width of its block (into the houses
    each side), the arch, its top, the eaves of its neighbours west (-1) and east (+1), its wash and the moment it stands in."""

    def __init__(self, way, wash, seed):
        p = plan.ARCHES[way]
        self.way, self.wash, self.seed = way, wash, seed
        self.o, self.t, self.gap, self.spring, self.top = p["o"], p["t"], p["gap"], p["spring"], p["top"]
        self.eaves = {-1: p["eaves"][0], 1: p["eaves"][1]}
        self.moment = "A" if p["a_only"] else "AB"
        self.r, self.d = p["gap"] / 2, plan.ARCH_DEPTH
        self.hw = {-1: self.r + p["sides"][0], 1: self.r + p["sides"][1]}                        # west and east of the middle: a pier over a lower house
        self.frame = Matrix.Translation((*self.o, 0.0)) @ Matrix.Rotation(math.atan2(self.t[1], self.t[0]), 4, "Z")


ARCHES = [Arch("passage_w", (0.80, 0.82, 0.68), 31), Arch("seastair", (0.93, 0.80, 0.74), 43), Arch("eaststair", (0.94, 0.88, 0.70), 47)]


def join(west, east):
    """Two houses of the row wall to wall: the shared wall is shared as high as the lower of them; above it the taller one has a free corner."""
    west.joined[1] = east.joined[-1] = min(west.h, east.h)


join(HOUSES[0], HOUSES[1])
HOUSES[1].joined[1] = ARCHES[0].top - PAD                  # the houses on the arches stand against the store's east end, the cafe's east end and the east
HOUSES[2].joined[1] = ARCHES[1].top - PAD                  # store's west end
HOUSES[3].joined[-1] = ARCHES[2].top - PAD

# the palette and the fading of B are the kit's (kit.py), shared by every area
from kit import (PAINT, BASE, BARE_LIME, DOOR, GLASS, STONE, ROPE, LAMP_GLASS, CRATE, CRATE_B, NET, FLOAT, BENCH, STEP, STEP_NOSE,  # noqa: E402
                 TILE, TILE_DARK, IRON, IRON_GREY, GERANIUM, BOUGAINVILLEA, LEAF, LEAF_DARK, TRUNK, POT, CLOTHS, faded)
STORM = spec.ART["harbour"]["storm"]  # B: the storm's line over the quay, the harbour's (the same night, the same sea)


def materials():
    """The materials the houses share; each house adds its own wash and base (house_materials)."""
    M = dict(paint=kit.flat("paint", PAINT), casing=kit.flat("casing", PAINT), door=kit.flat("door", DOOR),
             glass=kit.flat("glass", GLASS), stone=kit.flat("stone", STONE), tile=kit.flat("tile", TILE),
             tile_b=kit.flat("tile_b", TILE_DARK), roof_under=kit.flat("roof_under", TILE_DARK, both=True), pot=kit.flat("pot", POT),
             iron=kit.flat("iron", IRON), iron_grey=kit.flat("iron_grey", IRON_GREY),
             geranium=kit.flat("geranium", GERANIUM), bougainvillea=kit.flat("bougainvillea", BOUGAINVILLEA),
             step=kit.flat("step", STEP), step_nose=kit.flat("step_nose", STEP_NOSE),
             rope=kit.flat("rope", ROPE), lamp_glass=kit.flat("lamp_glass", LAMP_GLASS), crate=kit.flat("crate", CRATE),
             crate_b=kit.flat("crate_b", CRATE_B), net=kit.flat("net", NET), float=kit.flat("float", FLOAT), bench=kit.flat("bench", BENCH),
             void=kit.flat("glass_void", kit.VOID), leaf=kit.flat("leaf", LEAF), leaf_dark=kit.flat("leaf_dark", LEAF_DARK), trunk=kit.flat("trunk", TRUNK),
             base_tide=kit.flat("base_tide", second.TIDE_MARK))
    for name, colour in CLOTHS.items():
        M[name] = kit.flat(name, colour, both=True)
    return M


def house_materials(M, house, moment="A"):
    """A house's own (6.12): its wash, the tone of its trim a step lighter (painted as the wall: wash_), its one contrast of hue for the doors, shutters,
    sign and awning (the palette's role trim), its base, and the roof of the harbour (office.py's: one terracotta of a middle value, a lighter ridge)."""
    def of(colour):
        return colour if moment == "A" else faded(colour)
    key = "%s_%s" % (house.name, moment)
    return dict(M, wash=kit.flat("wash_" + key, of(house.wash)), tone=kit.flat("wash_tone_" + key, kit.lighter(of(house.wash))),
                trim=kit.flat("trim_" + key, of(house.trim)), awning=kit.flat("trim_awning_" + key, of(house.trim), both=True),
                base=kit.flat("base_" + key, of(BASE)), roof=kit.flat("tile_" + key, office.ROOF[moment]),
                roof_under=kit.flat("roof_under_row", office.ROOF_UNDER, both=True), ridge=kit.flat("tile_row_ridge", office.RIDGE))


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
    return windows, [(-house.w / 2 + 1.75, 3.0, 2.15)], [(house.w / 2 - 0.85, 0.9, 2.3)]


def body(M, house, windows, arches, doors, moment):
    """The walls of a house as one block with its windows, arches and doors cut."""
    cuts = [(Matrix.Translation((x, (REVEAL - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((w, REVEAL + 0.5, h, 1)), 0.0) for (x, z, w, h, _f) in windows]
    for (cu, w, spring) in arches:
        cuts += kit.arch_cuts(cu, w, spring, -0.5, -0.5, 0.5)
    cuts += [(Matrix.Translation((cu, 0.1, (h - 0.5) / 2)) @ Matrix.Diagonal((w, 0.6, h + 0.5, 1)), 0.0) for (cu, w, h) in doors]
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
        kit.potted(b, M, du - dw / 2 - 0.45, -0.35, 0.0, rng, 0.24, None)
        kit.potted(b, M, du + dw / 2 + 0.35, -0.3, 0.0, rng, 0.18)
    b.box(M["trim"], cu - r - 0.2, cu + r + 0.2, -0.02, 0.0, spring + r + 0.45, spring + r + 0.85)    # a board over the arch, for the store's name
    kit.wall_lamp(b, M, cu + r + 0.5, house.ground_h)


def bands(b, M, house):
    """The trim of a front, of the wall's tone (6.12): the base, one band over the ground floor and a low cornice of two steps, from end to end of the wall
    (up to the next house's wall, so that the row reads as one mass); quoins only where a corner is free: on a shared wall none, or only above the lower
    neighbour's eave."""
    u0, u1, h = house.u0, house.u1, house.h
    b.box(M["base"], u0, u1, -0.03, 0.0, -0.3, 0.9)
    z = house.ground_h - 0.12
    b.box(M["tone"], u0, u1, -0.02, 0.0, z, z + 0.22)
    for s, edge in ((-1, u0), (1, u1)):
        z, k = max(0.9, house.joined[s] + 0.3 if house.joined[s] else 0.9), 0
        while z < h - 0.6:                                                                          # quoins, long and short in turn
            reach = 0.42 if k % 2 == 0 else 0.28
            b.box(M["tone"], min(edge, edge - s * reach), max(edge, edge - s * reach), -0.012, 0.0, z, z + 0.38)
            z += 0.42
            k += 1
    kit.cornice(b, dict(M, paint=M["tone"]), u1 - u0 + 0.02, h, steps=((0.06, 0.10), (0.14, 0.08)), centre=(u0 + u1) / 2)


def roof(b, M, u0, u1, h):
    """The roof of a house as one soft mass (6.12): two slopes with the ridge along the front, each a slab over its underside with its edges all round,
    a lighter cap along the ridge, and the gables under it of the wall. No tiles: the row's roofs are seen from the quay edge on, or from far."""
    w, centre, t = u1 - u0 + 0.12, (u0 + u1) / 2, 0.10                   # t: how far a slope stands over its underside
    a, c = centre - w / 2, centre + w / 2
    slope = math.tan(PITCH)
    rise = (D / 2 + OVERHANG) * slope
    lift, drop = Vector((0, 0, t)), Vector((0, 0, 0.01))
    for v_edge in (-OVERHANG, D + OVERHANG):
        f = [Vector((a, v_edge, h)), Vector((c, v_edge, h)), Vector((c, D / 2, h + rise)), Vector((a, D / 2, h + rise))]
        if v_edge > 0:
            f.reverse()                                                    # counter-clockwise from above, so the top looks up
        b.quad(M["roof"], [p + lift for p in f])
        b.quad(M["roof_under"], [p - drop for p in reversed(f)])
        for p, q in zip(f, f[1:] + f[:1]):                                 # each edge's face looks out
            b.quad(M["roof"], [p - drop, q - drop, q + lift, p + lift])
    top = h + rise + t
    b.box(M["ridge"], a - 0.05, c + 0.05, D / 2 - 0.12, D / 2 + 0.12, top - 0.06, top + 0.08)
    e = OVERHANG * slope                                                   # the gables: the wall from the eave's height up under the slopes
    for u, s in ((u0, -1), (u1, 1)):
        for pts in ([(u, 0.0, h), (u, D, h), (u, D, h + e), (u, 0.0, h + e)], [(u, 0.0, h + e), (u, D, h + e), (u, D / 2, h + rise), (u, D / 2, h + rise)]):
            b.quad(M["wash"], pts if s > 0 else pts[::-1])                 # in this order a face looks to +u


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
            kit.window(b, Mm, x, z, w, h, REVEAL, FRAME, state, rng, box=box, void=void)
        worn = kit.weather_materials(house.name, faded(house.wash)) if moment == "B" else None
        if moment == "B":                                                        # what twelve winters left on the front (kit.WEATHER)
            kit.weather(b, worn, [wn[:4] for wn in windows],
                        [(cu, 0.0, w, top + w / 2) for (cu, w, top) in arches] + [(u, 0.0, w, h) for (u, w, h) in doors],
                        -house.w / 2, house.w / 2, 0.0, STORM, random.Random(house.seed + 7))
        if house.balcony_floor is not None:
            bu0, bu1, bz = -house.w / 2 + 0.35, house.w / 2 - 0.35, house.ground_h + house.balcony_floor * house.storey
            if moment == "B" and house.name in FALLEN_BALCONY:                   # its iron went (3.9 rust): it lies under where it hung, against the shut shop
                kit.balcony_fallen(b, Mm, worn, bu0, bu1, bz, (bu0 + 0.3, bu0 + 2.9), 0.0, random.Random(house.seed + 11))
            else:
                kit.balcony(b, Mm, bu0, bu1, bz, rng=rng if moment == "A" else None)
        if house.ground == "shop":
            shop_front(b, Mm, house, arches, rng, moment)
        else:
            store_front(b, Mm, house, arches, doors, rng, moment)
        bands(b, Mm, house)
        if moment == "B":
            b.box(Mm["base_tide"], house.u0, house.u1, -0.034, -0.03, 0.9, STORM)                            # the storm's line, darker under it
        h = house.h
        roof(b, Mm, house.u0, house.u1, h)
        cu = house.chimney_u
        b.box(Mm["tone"], cu - 0.3, cu + 0.3, D * 0.6, D * 0.6 + 0.5, h, h + 2.5)                        # a chimney with a little roof of its own
        b.box(Mm["ridge"], cu - 0.4, cu + 0.4, D * 0.6 - 0.1, D * 0.6 + 0.6, h + 2.5, h + 2.58)
        if house.joined[-1]:
            kit.downpipe(b, Mm, house.u0 + 0.06, h)                                                   # on the line of the shared wall: it hides the joint
        else:
            kit.downpipe(b, Mm, -house.w / 2 + 0.12, h)
        if moment == "A" and house.vine is not None:
            kit.bougainvillea(b, Mm, house.vine, 0.0, 0.0, house.ground_h + 1.9, rng, spread=1.0)
        if moment == "A" and house.laundry is not None:
            kit.laundry(b, Mm, -house.w / 2 + 0.4, house.w / 2 - 0.4, house.ground_h + house.laundry * house.storey - 0.25, rng, list(CLOTHS))
        b.objects("%s_%s" % (house.name, moment), smooth=("leaf", "leaf_dark", "geranium", "bougainvillea"), moment=moment)


def crown_line(A, side):
    """Whether the string course over the crown of an arch runs over the pier on that side: it does where the neighbour's eave is under it."""
    return A.eaves[side] < A.spring + A.r + 0.32


def build_arch(M, A):
    """A house on an arch over a lane (DESIGN 6.12): a block between its neighbours, the barrel vault through it, a ring of the wall's tone and jambs of
    stone, a string course over the crown, quoins on a corner that stands free over a lower neighbour, a terrace on top behind a parapet on the front, the back and
    each side whose neighbour is lower than the top, pots on the parapet and a lantern hung in the vault. On a side whose neighbour is lower than the crown the
    block stands out over that roof as a pier (plan.ARCHES sides), from the neighbour's eave up, so it never lies in the plane of the neighbour's front. Heights over
    the sea (its frame is at 0)."""
    rng = random.Random(A.seed)
    tone = kit.flat("wash_tone_" + A.way, kit.lighter(A.wash))                                          # its trim, a step lighter than its wall
    M = dict(M, wash=kit.flat("wash_" + A.way, A.wash), base=kit.flat("base_" + A.way, BASE), tone=tone)
    (w, hw), r, d, spring, top = (A.hw[-1], A.hw[1]), A.r, A.d, A.spring, A.top
    inner = r + plan.ARCH_OVERLAP                                                                      # the block between the neighbours' walls
    kit.cut_block(A.way + "_body", M["wash"], A.frame, -inner, inner, 0.0, d, plan.ARCH_ZBOT, top, kit.arch_cuts(0.0, A.gap, spring, plan.ARCH_ZBOT - 0.5, -0.5, d + 0.5),
              moment=A.moment)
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
    b.box(M["base"], -inner, inner, -0.03, 0.0, plan.ARCH_ZBOT, foot + 0.9)
    crown = spring + r
    if crown + 0.5 < top - 0.15:
        b.box(tone, -wide[-1], wide[1], -0.02, 0.0, crown + 0.32, crown + 0.5)                             # a string course over the crown, where there is room
    for side in (-1, 1):
        z, k = A.eaves[side] + 0.3, 0
        while z < top - 0.4:                                                                           # quoins on a corner over a lower neighbour
            reach = 0.38 if k % 2 == 0 else 0.25
            edge = side * A.hw[side]
            b.box(tone, min(edge, edge - side * reach), max(edge, edge - side * reach), -0.012, 0.0, z, z + 0.36)
            z += 0.4
            k += 1
    kit.cornice(b, dict(M, paint=tone), w + hw, top, steps=((0.06, 0.10), (0.14, 0.08)), centre=(hw - w) / 2)
    par, ph = 0.2, 0.85                                                                                # the terrace: against a taller neighbour's wall no parapet
    walls = [(-w, hw, 0.0, par), (-w, hw, d - par, d)]
    walls += [(hw - par, hw, 0.0, d) if side > 0 else (-w, -w + par, 0.0, d) for side in (-1, 1) if A.eaves[side] < top]
    for (u0, u1, v0, v1) in walls:
        b.box(M["wash"], u0, u1, v0, v1, top, top + ph)
        b.box(M["stone"], u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, top + ph, top + ph + 0.07)
    for u in (-w + 0.5, 0.25, hw - 0.6):
        kit.potted(b, M, u + rng.uniform(-0.1, 0.1), 0.1, top + ph + 0.07, rng, 0.15, "geranium" if u < 0 else "bougainvillea")
    b.tube(M["iron"], (0.0, d / 2, crown - 0.02), (0.0, d / 2, crown - 0.6), 0.012, n=4)               # a lantern hung from the crown of the vault
    b.tube(M["iron"], (0.0, d / 2, crown - 1.0), (0.0, d / 2, crown - 0.6), 0.16, n=6, r2=0.1)
    b.sphere(M["paint"], (0.0, d / 2, crown - 0.9), 0.1)
    b.objects(A.way, smooth=("leaf", "geranium", "bougainvillea"), moment=A.moment)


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


ROPED = (-13.5, 12.5, 32.0)        # the bollards a boat is moored to: a line from each to the water
COILED = (-20.0, 6.0, 38.5)        # a coil of rope beside these


def quay_props():
    """Where the props of the quay stand: (kind, x, y, extra). The bollards and the lamps are the plan's; the rest stands within 1.5 m of a front, out of
    the way along the quay."""
    west, store, pier, east = HOUSES
    out = [("bollard", x, plan.quay_face(x) + plan.BOLLARD_IN, None) for x in plan.BOLLARDS]
    out += [("lamp", x, plan.quay_face(x) + plan.LAMP_IN, None) for x in plan.LAMPS]
    out.append(("bench",) + in_front(west, -1.95, 0.35) + (west.angle,))
    out.append(("crates",) + in_front(store, -2.25, 0.55) + (store.angle,))
    out.append(("net",) + in_front(store, -0.35, 1.0) + (None,))
    out.append(("bench",) + in_front(pier, 2.0, 0.35) + (pier.angle,))
    out.append(("crates",) + in_front(east, 2.3, 0.55) + (east.angle,))
    out.append(("net",) + in_front(east, 0.9, 1.1) + (None,))
    return out


def build_quay(M):
    """The props of the quay along the row: the bollards (a line from three of them to the water, a coil of rope by three) and the lamps, in both
    moments as the plan's are (but those under the heap of B, which stand in A only); benches against the shop and the cafe, fish crates and heaps of net
    before the two boat stores, in A only (the living past). The lamp at the sea stair is broken in B (spec.QUAY_LAMPS dark_b)."""
    rng = random.Random(53)
    both, past, now = kit.Builder(Matrix.Identity(4)), kit.Builder(Matrix.Identity(4)), kit.Builder(Matrix.Identity(4))
    z = PAD
    under = (min(r[0] for r in plan.HEAP_ROWS) - 0.3, max(r[1] for r in plan.HEAP_ROWS) + 0.3)
    for kind, x, y, extra in quay_props():
        where = past if under[0] < x < under[1] else both
        if kind == "bollard":
            kit.bollard(where, M, x, y, z, rope=(-math.pi / 2 - 0.25) if x in ROPED else None)
            if x in COILED:
                kit.coil(past, M, x + 0.75, y + 0.35, z)
        elif kind == "lamp" and x in spec.QUAY_LAMPS["dark_b"]:                                         # the lamp at the sea stair: lit in A, broken in B
            kit.quay_lamp(past, M, x, y, z, plan.LAMP_H)
            kit.quay_lamp(now, M, x, y, z, plan.LAMP_H, broken=True)
        elif kind == "lamp":
            kit.quay_lamp(where, M, x, y, z, plan.LAMP_H)
        elif kind == "bench":
            kit.bench(past, M, x, y, z, extra)
        elif kind == "crates":
            kit.crates(past, M, x, y, z, extra, rng, n=5)
        elif kind == "net":
            kit.net_heap(past, M, x, y, z, rng)
    both.objects("quay")
    past.objects("quay_a", smooth=("net", "float"), moment="A")
    now.objects("quay_b", moment="B")


# The pieces of the slice: tools/art/export.py writes each into a file of its own with its own occlusion map, and bakes only those it is asked for
# (--only), so a change to one building bakes that building. Every piece stands in the scene while one is baked: they occlude each other.
PIECES = ("row", "lanes", "quay", "second", "office", "gate", "hut", "loft")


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
    piece("lanes", lambda: ([build_arch(M, arch) for arch in ARCHES], build_passage(M)))
    piece("quay", lambda: build_quay(M))
    piece("second", lambda: second.build(M, BASE, REVEAL, FRAME, WIN_W))
    piece("office", lambda: office.build(second.materials(M, BASE), REVEAL, FRAME))
    piece("gate", lambda: gate.build(M))
    piece("hut", lambda: hut.build(second.materials(M, BASE), REVEAL, FRAME))
    piece("loft", lambda: loft.build(M))

