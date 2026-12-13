"""The art of the market (DESIGN 7.2, 6.12), the trial of the look made in Blender over the generator's plan: the houses of the market, each a plain
volume on the footprint, the eave and the roof of its building in the plan (plan.py holds the plan's numbers, checked against the plan by test_art).

tools/art/export.py imports this file and runs build_art() into an empty scene; a piece is looked at in the game's own picture (`tools/harbour.ps1 -Area
market -Only stall_w -Shots`, docs/BUILD.md "Making a piece of the harbour"). The parts and the palette are the harbour's kit (art/harbour/kit.py), so
the market reads as one family with the quay.

A house of the plan is built in the frame of its front: u along the front (its middle 0), v in from the face of the front wall, z metres over the sea.
Its four walls are faces, each with a frame of its own in which the kit's parts are drawn as on a front: `front`, `back`, `end0` (the end at u < 0) and
`end1`. What a house has on each face is chosen here (the look); where it stands, how tall it is and its roof are the plan's.
"""
import math
import os
import random
import sys

import numpy as np

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit and the roof's colours (office.py)
sys.path.insert(0, HERE)                                                # first: this area's plan.py, not the harbour's
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec (last: tools/map has a plan of its own)
import kit                  # noqa: E402
import office               # noqa: E402
import plan                 # noqa: E402
import hall                 # noqa: E402
import ground               # noqa: E402
import props                # noqa: E402
import terrain              # noqa: E402
from island import spec     # noqa: E402

REVEAL = 0.22                      # how far a window lies back in the wall (the harbour's)
FRAME = 0.08                       # the flat frame round a window, of the wall's tone
WIN = (0.9, 1.3)                   # a window's width and height
SILL = 1.0                         # a window's sill over its floor
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed
DOOR_H = 2.15


class PlanHouse:
    """A house of the plan (`p`: its numbers in plan.py, named `tag`) and its look, built in `moments`: `wash` the wall, `trim` its one contrast of hue (door, shutters: DESIGN 6.12), `openings`
    a list of (face, kind, u, level) with kind 'window', 'door' or 'store' (a wide door of planks), level the floor over the pad it opens from (0: the pad)
    or 'square' (the threshold on the market square, spec.SQUARE_Z); `boxes`: the windows that carry a box of geraniums in A (their index in `openings`);
    `lamp`: (face, u, level) of a lantern on an iron arm over a door of that level."""

    def __init__(self, tag, p, wash, trim, seed, openings, boxes=(), lamp=None, moments=("A", "B")):
        self.tag, self.wash, self.trim, self.seed, self.moments = tag, wash, trim, seed, moments
        self.openings, self.boxes, self.lamp = openings, boxes, lamp
        self.w, self.d = p["w"], p["d"]
        self.foot, self.pad, self.eave, self.ridge, self.over = p["foot"], p["pad"], p["eave"], p["ridge"], p["over"]
        self.chimney = p["chimney"]                                       # None: the plan's has none
        self.storey = (self.eave - self.pad) / 2                         # two floors over the pad share what the plan's eave leaves
        self.frame = Matrix.Translation((*p["front"], 0.0)) @ Matrix.Rotation(p["turn"], 4, "Z")
        self.u0, self.u1 = -self.w / 2, self.w / 2

    def floor(self, level):
        """The height of a level over the sea: floor k over the pad (0: the pad), or 'square'."""
        return spec.SQUARE_Z if level == "square" else self.pad + level * self.storey

    def faces(self):
        """{face: (its frame in the house's frame, its length)}: on each, u runs along the face seen from outside and v goes into the house."""
        return dict(front=(Matrix(), self.w),
                    back=(Matrix.Translation((0.0, self.d, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z"), self.w),
                    end0=(Matrix.Translation((self.u0, self.d / 2, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), self.d),
                    end1=(Matrix.Translation((self.u1, self.d / 2, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), self.d))


# the stall stair's west house (DESIGN 8.3): its front along the stair with the door at the pad, its south end on the square with the store of a stall
# keeper at the foot, at its east corner (west of it the ground rises toward the hall lane); a warm rose lime, the doors and shutters a sage across from it, about 0.2 under it in value
STALL_W = PlanHouse("stall_w", plan.HOUSES["stall_w"], (0.88, 0.70, 0.58), (0.50, 0.60, 0.50), 53,
                    [("front", "door", 1.0, 0), ("front", "window", -1.6, 0), ("front", "window", -1.6, 1), ("front", "window", 1.0, 1),
                     ("end0", "store", 0.85, "square"), ("end0", "window", 0.0, 0), ("end0", "window", 0.0, 1),
                     ("end1", "window", 0.0, 1), ("back", "window", -1.4, 1), ("back", "window", 1.4, 1)],
                    boxes=(1,), lamp=("end0", -0.2, "square"))
# the stall stair's east house: its front along the stair (west), the door at the pad; its south end toward the square, its back on the orchard; a pale
# ochre lime, the doors and shutters a cool grey blue (6.12: a cool trim on a warm wall)
STALL_E = PlanHouse("stall_e", plan.HOUSES["stall_e"], (0.92, 0.82, 0.62), (0.50, 0.58, 0.68), 59,
                    [("front", "door", -1.0, 0), ("front", "window", 1.6, 0), ("front", "window", 1.6, 1), ("front", "window", -1.0, 1),
                     ("end1", "window", 0.0, 0), ("end1", "window", 0.0, 1), ("end0", "window", 0.0, 1),
                     ("back", "window", -1.4, 1), ("back", "window", 1.4, 1)],
                    boxes=(2,))
# the fallen house of the market in A (DESIGN 7.12): a narrow house of two floors across the way that its rubble makes in B, its door on the south end
# toward the square; a warm sand lime, a rust trim (the warm one of the row, on a sand wall a step from the stall houses)
FALLEN_A = PlanHouse("fallen", plan.FALLEN, (0.90, 0.78, 0.60), (0.62, 0.40, 0.30), 61,
                     [("end1", "door", 0.0, 0), ("front", "window", -0.9, 0), ("front", "window", 0.9, 1), ("end1", "window", 0.0, 1),
                      ("back", "window", 0.0, 1), ("end0", "window", 0.0, 1)],
                     boxes=(1,), moments=("A",))
HOUSES = [STALL_W, STALL_E]


def materials(house, moment):
    """A house's materials in one moment (DESIGN 6.12): its wash, the trim's tone a step lighter (kit.lighter), its contrast of hue, its base, the roof
    of the harbour (office.py: one terracotta of a middle value, a lighter ridge); B is A after twelve winters (kit.faded)."""
    def of(colour):
        return colour if moment == "A" else kit.faded(colour)
    key = "%s_%s" % (house.tag, moment)
    return dict(paint=kit.flat("paint", kit.PAINT), casing=kit.flat("casing", kit.PAINT), glass=kit.flat("glass", kit.GLASS),
                stone=kit.flat("stone", kit.STONE), iron=kit.flat("iron", kit.IRON), iron_grey=kit.flat("iron_grey", kit.IRON_GREY),
                pot=kit.flat("pot", kit.POT), leaf=kit.flat("leaf", kit.LEAF), geranium=kit.flat("geranium", kit.GERANIUM),
                step=kit.flat("step", kit.STEP),
                wash=kit.flat("wash_" + key, of(house.wash)), tone=kit.flat("wash_tone_" + key, kit.lighter(of(house.wash))),
                trim=kit.flat("trim_" + key, of(house.trim)), door=kit.flat("door_" + key, of(house.trim)),
                base=kit.flat("base_" + key, of(kit.BASE)), roof=kit.flat("tile_" + key, office.ROOF[moment]),
                roof_under=kit.flat("roof_under_market", office.ROOF_UNDER, both=True), ridge=kit.flat("tile_market_ridge", office.RIDGE))


def opening_size(kind):
    """(width, height) of an opening's hole."""
    return dict(window=WIN, door=(1.0, DOOR_H), store=(1.3, 2.3))[kind]


def body(Mm, house, moment, rng):
    """The four walls as one block from under the ground to the eave, every opening cut through its face. Returns the openings with their jitter."""
    faces = house.faces()
    cuts, placed = [], []
    for face, kind, u, level in house.openings:
        fm, _length = faces[face]
        w, h = opening_size(kind)
        z = house.floor(level) + (SILL if kind == "window" else 0.0)
        if kind == "window":
            u, z = u + rng.uniform(-JITTER, JITTER), z + rng.uniform(-JITTER, JITTER)
        placed.append((face, kind, u, z, w, h))
        cuts.append((fm @ Matrix.Translation((u, (REVEAL - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((w, REVEAL + 0.5, h, 1)), 0.0))
    kit.cut_block("%s_body_%s" % (house.tag, moment), Mm["wash"], house.frame, house.u0, house.u1, 0.0, house.d, house.foot - 0.6, house.eave, cuts,
                  moment=moment)
    return placed


def door(b, Mm, u, z, w, h, moment, wide=False):
    """A door at the back of its hole: leaves of the trim (planks for a store), a frame of stone and a step. In B the paint is gone to grey (faded)."""
    rng = random.Random(int(u * 100) + int(z * 10))
    if wide:
        kit.plank_doors(b, Mm, Mm["door"], u - w / 2, u + w / 2, REVEAL + 0.12, z, z + h, rng)
    else:
        b.box(Mm["door"], u - w / 2, u + w / 2, REVEAL + 0.12, REVEAL + 0.18, z, z + h)
        for z0, z1 in ((z + 0.2, z + 1.0), (z + 1.15, z + h - 0.15)):
            b.box(Mm["door"], u - w / 2 + 0.1, u + w / 2 - 0.1, REVEAL + 0.09, REVEAL + 0.12, z0, z1)
        b.sphere(Mm["iron"], (u + w / 2 - 0.15, REVEAL + 0.08, z + 1.05), 0.035)
    for (u0, u1, z0, z1) in ((u - w / 2 - 0.16, u - w / 2, z, z + h + 0.16), (u + w / 2, u + w / 2 + 0.16, z, z + h + 0.16),
                             (u - w / 2, u + w / 2, z + h, z + h + 0.16)):
        b.box(Mm["stone"], u0, u1, -0.04, 0.0, z0, z1)
    b.box(Mm["step"], u - w / 2 - 0.1, u + w / 2 + 0.1, -0.30, REVEAL + 0.12, z - 0.12, z + 0.02)


def bands(b, Mm, house, face, length):
    """The trim of a face, of the wall's tone (6.12): the base of stone colour up to the pad (the house's plinth), one band at the pad, quoins at both ends;
    on the eave sides (front and back) a low cornice of two steps."""
    a, c = -length / 2, length / 2
    b.box(Mm["base"], a, c, -0.03, 0.0, house.foot - 0.3, house.pad - 0.1)
    b.box(Mm["tone"], a, c, -0.025, 0.0, house.pad - 0.1, house.pad + 0.12)
    for s, edge in ((-1, a), (1, c)):
        z, k = house.pad + 0.4, 0
        while z < house.eave - 0.6:                                         # quoins, long and short in turn
            reach = 0.42 if k % 2 == 0 else 0.28
            b.box(Mm["tone"], min(edge, edge - s * reach), max(edge, edge - s * reach), -0.012, 0.0, z, z + 0.38)
            z += 0.42
            k += 1
    if face in ("front", "back"):
        kit.cornice(b, dict(Mm, paint=Mm["tone"]), length + 0.02, house.eave, steps=((0.06, 0.10), (0.14, 0.08)))


def roof(b, Mm, house):
    """The roof as the plan builds it (its collider): two slopes from the eave at the overhang's edge up to the ridge along the middle of the depth, each a
    slab over its underside with its edges all round, a lighter cap along the ridge, the gables of the wall under it; and the chimney of the plan."""
    over, d, h = house.over, house.d, house.eave
    a, c = house.u0 - over, house.u1 + over
    rise = house.ridge - h
    slope = rise / (d / 2 + over)
    t = 0.10
    lift, drop = Vector((0, 0, t)), Vector((0, 0, 0.01))
    for v_edge in (-over, d + over):
        f = [Vector((a, v_edge, h)), Vector((c, v_edge, h)), Vector((c, d / 2, h + rise)), Vector((a, d / 2, h + rise))]
        if v_edge > 0:
            f.reverse()                                                    # counter-clockwise from above, so the top looks up
        b.quad(Mm["roof"], [p + lift for p in f])
        b.quad(Mm["roof_under"], [p - drop for p in reversed(f)])
        for p, q in zip(f, f[1:] + f[:1]):                                 # each edge's face looks out
            b.quad(Mm["roof"], [p - drop, q - drop, q + lift, p + lift])
    top = h + rise + t
    b.box(Mm["ridge"], a - 0.05, c + 0.05, d / 2 - 0.12, d / 2 + 0.12, top - 0.06, top + 0.08)
    e = over * slope                                                       # the gables: the wall from the eave up under the slopes
    for u, s in ((house.u0, -1), (house.u1, 1)):
        for pts in ([(u, 0.0, h), (u, d, h), (u, d, h + e), (u, 0.0, h + e)], [(u, 0.0, h + e), (u, d, h + e), (u, d / 2, h + rise), (u, d / 2, h + rise)]):
            b.quad(Mm["wash"], pts if s > 0 else pts[::-1])                # in this order a face looks to +u
    ch = house.chimney
    if ch is None:
        return
    half = ch["side"] / 2
    b.box(Mm["tone"], ch["u"] - half, ch["u"] + half, ch["v"] - half, ch["v"] + half, h, ch["top"] - 0.08)
    b.box(Mm["ridge"], ch["u"] - half - 0.08, ch["u"] + half + 0.08, ch["v"] - half - 0.08, ch["v"] + half + 0.08, ch["top"] - 0.08, ch["top"])


def build_house(house):
    """A house in both moments. B (twelve years on, the house shut, DESIGN 3.9): the wash, the trim and the doors faded, the shutters shut or gone (timber in
    the open), no flowers; the roof weathered. The same rng draws the same openings in both."""
    for moment in house.moments:
        rng = random.Random(house.seed)
        Mm = materials(house, moment)
        placed = body(Mm, house, moment, rng)
        faces = house.faces()
        builders = {face: kit.Builder(house.frame @ fm) for face, (fm, _length) in faces.items()}
        for k, (face, kind, u, z, w, h) in enumerate(placed):
            b = builders[face]
            if kind == "window":
                if moment == "A":
                    state = "shut" if (k + house.seed) % 5 == 3 else "open"
                else:
                    state = None if (k + house.seed) % 3 == 0 else "shut"
                kit.window(b, Mm, u, z, w, h, REVEAL, FRAME, state, rng, box=(moment == "A" and k in house.boxes))
            else:
                door(b, Mm, u, z, w, h, moment, wide=(kind == "store"))
        for face, (_fm, length) in faces.items():
            bands(builders[face], Mm, house, face, length)
        if house.lamp is not None:
            face, u, level = house.lamp
            kit.wall_lamp(builders[face], Mm, u, house.floor(level) + opening_size("store")[1] + 0.6)
        kit.downpipe(builders["front"], Mm, house.u0 + 0.12, house.eave, foot=house.foot)
        top = kit.Builder(house.frame)
        roof(top, Mm, house)
        for face, b in builders.items():
            b.objects("%s_%s_%s" % (house.tag, face, moment), smooth=("leaf", "geranium"), moment=moment)
        top.objects("%s_roof_%s" % (house.tag, moment), moment=moment)


def build_fallen_b():
    """The fallen house in B (DESIGN 7.12): it slid down the slope; the stumps of its side walls line the way, each where the plan's solid stands
    (edges.fallen_house), its top broken in steps, and its rubble lies on the way, low, stones of its wall, shards of its roof. Nothing of timber is left
    (DESIGN 3.9, Rot)."""
    F, f = plan.FALLEN, spec.FALLEN_HOUSE
    h = FALLEN_A
    Mm = materials(h, "B")
    b = kit.Builder(h.frame)
    L, mid = F["w"], F["d"] / 2
    rng = random.Random(67)
    for sg in (-1, 1):                                                   # sg +1: the west side (the front, v < mid)
        v = mid - sg * (F["way_w"] / 2 + f["stump"])
        for k in range(4):
            u = L / 2 - (k + 0.5) * L / 4                                 # the way runs to -u (north): its stumps from the south end
            zz = F["stumps"][k]
            top = zz + f["stumps"][(k + (sg > 0)) % 2]
            a, c = u - (L / 4 - 0.2) / 2, u + (L / 4 - 0.2) / 2
            b.box(Mm["wash"], a, c, v - f["stump"] / 2, v + f["stump"] / 2, zz - 0.6, top - 0.25)
            cut = rng.uniform(0.25, 0.55)                                 # the broken top: two courses stepping down
            b.box(Mm["stone"], a, a + (c - a) * cut, v - f["stump"] / 2, v + f["stump"] / 2, top - 0.25, top)
            b.box(Mm["stone"], a + (c - a) * cut, c, v - f["stump"] / 2 + 0.03, v + f["stump"] / 2 - 0.03, top - 0.25, top - 0.12)
    for _ in range(46):                                                   # the rubble on the way, low enough to walk over as drawn
        u = rng.uniform(-L / 2, L / 2)
        v = mid + rng.uniform(-F["way_w"] / 2, F["way_w"] / 2)
        z = np.interp(L / 2 - u, (0.0, L), (F["stumps"][0], F["stumps"][-1]))
        s = rng.uniform(0.12, 0.28)
        mat = Mm["roof"] if rng.random() < 0.3 else (Mm["stone"] if rng.random() < 0.5 else Mm["wash"])
        b.cube(mat, Matrix.Translation((u, v, z + s * 0.2)) @ Matrix.Rotation(rng.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "X"),
               (s, s * rng.uniform(0.6, 1.0), s * 0.45))
    b.objects("fallen_B", moment="B")


PIECES = tuple(house.tag for house in HOUSES) + ("hall", "fallen", "square", "orchard", "stalls", "grass", "ground", "rock")


def build_art():
    """Every piece of the market, into the open scene (tools/art/export.py calls this for the game); each object carries the name of its piece."""
    import bpy

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    for house in HOUSES:
        piece(house.tag, lambda house=house: build_house(house))
    piece("hall", hall.build)
    piece("fallen", lambda: (build_house(FALLEN_A), build_fallen_b()))
    piece("square", ground.build_square)
    piece("orchard", ground.build_orchard)
    piece("stalls", props.build_stalls)
    piece("grass", props.build_grass)
    piece("ground", terrain.build_ground)
    piece("rock", terrain.build_rock)
