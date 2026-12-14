"""A plain house of the plan in the kit (DESIGN 6.12), shared by the areas of art (the market, the plain houses of the lanes, the mule road and the fill):
a plain volume on the footprint, the eave and the roof of its building in the plan (each area's plan.py holds the plan's numbers, checked against the
plan by tools/map/tests/test_art.py), its openings cut through its walls, the kit's windows, doors and trim on its faces.

A house of the plan is built in the frame of its front: u along the front (its middle 0), v in from the face of the front wall, z metres over the sea.
Its four walls are faces, each with a frame of its own in which the kit's parts are drawn as on a front: `front`, `back`, `end0` (the end at u < 0) and
`end1`. What a house has on each face is chosen by its area (the look); where it stands, how tall it is and its roof are the plan's.
"""
import math
import random

from mathutils import Matrix, Vector

import kit
import office
from island import spec


REVEAL = 0.22                      # how far a window lies back in the wall (the harbour's)
FRAME = 0.08                       # the flat frame round a window, of the wall's tone
WIN = (0.9, 1.3)                   # a window's width and height
SILL = 1.0                         # a window's sill over its floor
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed
DOOR_H = 2.15
RUIN_DROP = 1.0                    # B, a house whose roof fell: how far under the eave its walls stand whole, their heads broken over that
COPING = 0.09                      # the coping on a flat roof's parapet, inside the plan's height of the parapet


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
        self.storeys = p.get("storeys", 2)                                 # the floors over the pad share what the plan's eave leaves
        self.storey = (self.eave - self.pad) / self.storeys
        self.kind, self.along, self.ruin_b = p.get("roof", "gable"), p.get("along", True), p.get("ruin_b", False)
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


def materials(house, moment):
    """A house's materials in one moment (DESIGN 6.12): its wash, the trim's tone a step lighter (kit.lighter), its contrast of hue, its base, the roof
    of the harbour (office.py: one terracotta of a middle value, a lighter ridge); B is A after twelve winters (kit.faded)."""
    def of(colour):
        return colour if moment == "A" else kit.faded(colour)
    key = "%s_%s" % (house.tag, moment)
    return dict(paint=kit.flat("paint", kit.PAINT), casing=kit.flat("casing", kit.PAINT), glass=kit.flat("glass", kit.GLASS), void=kit.flat("glass_void", kit.VOID),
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


def wall_top(house, moment):
    """The height the walls stand whole to: the eave, or in B under it when the roof fell (the heads above are broken, ruin_top)."""
    return house.eave - RUIN_DROP if moment == "B" and house.ruin_b else house.eave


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
    kit.cut_block("%s_body_%s" % (house.tag, moment), Mm["wash"], house.frame, house.u0, house.u1, 0.0, house.d, house.foot - 0.6, wall_top(house, moment), cuts,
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


def bands(b, Mm, house, face, length, top=None):
    """The trim of a face, of the wall's tone (6.12): the base of stone colour up to the pad (the house's plinth), one band at the pad, quoins at both ends;
    on the eave sides (front and back) a low cornice of two steps."""
    a, c = -length / 2, length / 2
    b.box(Mm["base"], a, c, -0.03, 0.0, house.foot - 0.3, house.pad - 0.1)
    b.box(Mm["tone"], a, c, -0.025, 0.0, house.pad - 0.1, house.pad + 0.12)
    for s, edge in ((-1, a), (1, c)):
        z, k = house.pad + 0.4, 0
        while z < (house.eave if top is None else top) - 0.6:                                         # quoins, long and short in turn
            reach = 0.42 if k % 2 == 0 else 0.28
            b.box(Mm["tone"], min(edge, edge - s * reach), max(edge, edge - s * reach), -0.012, 0.0, z, z + 0.38)
            z += 0.42
            k += 1
    if face in ("front", "back") and top is None:                           # no cornice on a broken head
        kit.cornice(b, dict(Mm, paint=Mm["tone"]), length + 0.02, house.eave, steps=((0.06, 0.10), (0.14, 0.08)))


def roof(b, Mm, house):
    """The roof as the plan builds it (its collider), by its kind: a gable with its ridge along the front (below), or across it, a hipped roof, a shed
    roof high at the back, a flat roof behind a parapet."""
    if house.kind == "gable" and not house.along:
        return gable_across(b, Mm, house)
    if house.kind == "hip":
        return hip(b, Mm, house)
    if house.kind == "shed":
        return shed(b, Mm, house)
    if house.kind == "flat":
        return flat(b, Mm, house)
    return gable_along(b, Mm, house)


def slab(b, Mm, pts, t=0.10):
    """A slope of tile over the points (anticlockwise from above, three or four): its top a tile's thickness up, its underside, its edges all round."""
    lift, drop = Vector((0, 0, t)), Vector((0, 0, 0.01))
    f = [Vector(p) for p in pts]
    b.quad(Mm["roof"], [p + lift for p in f])
    b.quad(Mm["roof_under"], [p - drop for p in reversed(f)])
    for p, q in zip(f, f[1:] + f[:1]):
        b.quad(Mm["roof"], [p - drop, q - drop, q + lift, p + lift])


def gable_across(b, Mm, house):
    """A gable whose ridge runs from the front to the back over the middle of the width (houses.house, not `along`): two slopes from the eave at the
    overhang's edge, the gables over the front and the back walls up under them."""
    over, d, h = house.over, house.d, house.eave
    a, c = house.u0 - over, house.u1 + over
    rise = house.ridge - h
    slab(b, Mm, [(a, d + over, h), (a, -over, h), (0.0, -over, h + rise), (0.0, d + over, h + rise)])
    slab(b, Mm, [(c, -over, h), (c, d + over, h), (0.0, d + over, h + rise), (0.0, -over, h + rise)])
    b.box(Mm["ridge"], -0.12, 0.12, -over - 0.05, d + over + 0.05, h + rise + 0.04, h + rise + 0.18)
    e = rise * over / (house.w / 2 + over)                                  # the slope's height over the eave where it crosses the wall
    for v, s in ((0.0, 1), (d, -1)):
        pts = [(house.u0, v, h), (house.u1, v, h), (house.u1, v, h + e), (0.0, v, h + rise), (house.u0, v, h + e)]
        b.quad(Mm["wash"], pts if s > 0 else pts[::-1])                    # in this order the face looks to -v (the front's outside)


def hip(b, Mm, house):
    """A hipped roof (houses.house): four slopes from the eave at the overhang's edge up to a short ridge along the longer side, |w - d| / 2 each way."""
    over, d, h, w = house.over, house.d, house.eave, house.w
    top = house.ridge
    a, c, f, k = house.u0 - over, house.u1 + over, -over, d + over
    r = abs(w - d) / 2
    if w >= d:
        r0, r1 = (-r, d / 2, top), (r, d / 2, top)
        slab(b, Mm, [(a, f, h), (c, f, h), r1, r0])
        slab(b, Mm, [(c, k, h), (a, k, h), r0, r1])
        slab(b, Mm, [(c, f, h), (c, k, h), r1])
        slab(b, Mm, [(a, k, h), (a, f, h), r0])
    else:
        r0, r1 = (0.0, d / 2 - r, top), (0.0, d / 2 + r, top)
        slab(b, Mm, [(a, f, h), (c, f, h), r0])
        slab(b, Mm, [(c, k, h), (a, k, h), r1])
        slab(b, Mm, [(c, f, h), (c, k, h), r1, r0])
        slab(b, Mm, [(a, k, h), (a, f, h), r0, r1])
    b.box(Mm["ridge"], min(r0[0], r1[0]) - 0.12, max(r0[0], r1[0]) + 0.12, min(r0[1], r1[1]) - 0.12, max(r0[1], r1[1]) + 0.12, top + 0.04, top + 0.16)


def shed(b, Mm, house):
    """A shed roof (houses.house): one slope from the eave at the overhang's edge over the front up to the back (the high side away from the street), the
    ends and the back wall up under it."""
    over, d, h = house.over, house.d, house.eave
    a, c = house.u0 - over, house.u1 + over
    rise = house.ridge - h
    slab(b, Mm, [(a, -over, h), (c, -over, h), (c, d + over, h + rise), (a, d + over, h + rise)])

    def under(v):                                                           # the slope's height over the wall's line at v
        return h + rise * (v + over) / (d + 2 * over)
    for u, s in ((house.u0, -1), (house.u1, 1)):
        pts = [(u, 0.0, h), (u, d, h), (u, d, under(d)), (u, 0.0, under(0.0))]
        b.quad(Mm["wash"], pts if s > 0 else pts[::-1])                    # in this order a face looks to +u
    b.quad(Mm["wash"], [(house.u1, d, h), (house.u0, d, h), (house.u0, d, under(d)), (house.u1, d, under(d))])
    b.quad(Mm["wash"], [(house.u0, 0.0, h), (house.u1, 0.0, h), (house.u1, 0.0, under(0.0)), (house.u0, 0.0, under(0.0))])


def flat(b, Mm, house):
    """A flat roof: a terrace of the wall's tone at the eave behind a parapet (spec.HOUSE parapet) capped by a coping of the wall's tone, on the wall's line as the plan's."""
    P = spec.HOUSE["parapet"]
    h, th = P["h"], P["thick"] / 2
    u0, u1, d = house.u0, house.u1, house.d
    b.box(Mm["tone"], u0 + 0.01, u1 - 0.01, 0.01, d - 0.01, house.eave - 0.02, house.eave + 0.02)
    for (a0, a1, v0, v1) in ((u0 - th, u1 + th, -th, th), (u0 - th, u1 + th, d - th, d + th), (u0 - th, u0 + th, th, d - th), (u1 - th, u1 + th, th, d - th)):
        b.box(Mm["wash"], a0, a1, v0, v1, house.eave, house.eave + h - COPING)
        b.box(Mm["tone"], a0 - 0.04, a1 + 0.04, v0 - 0.04, v1 + 0.04, house.eave + h - COPING, house.eave + h)


def ruin_top(b, Mm, house, rng):
    """B, a house whose roof fell (houses.house `ruined`): over the walls' whole height (wall_top) their heads broken, pieces of uneven width whose
    height wanders (a random walk, not teeth of a battlement) from the whole height up to most of a metre over the old eave, lowest toward the middle
    of a wall where it fell outward; read against the sky from the street below."""
    th, z0 = 0.45, house.eave - RUIN_DROP
    for (u0, u1, v0, v1) in ((house.u0, house.u1, 0.0, th), (house.u0, house.u1, house.d - th, house.d), (house.u0, house.u0 + th, th, house.d - th),
                             (house.u1 - th, house.u1, th, house.d - th)):
        along_u = u1 - u0 > v1 - v0
        a, c = (u0, u1) if along_u else (v0, v1)
        x, h = a, rng.uniform(1.0, 1.6)
        while x < c - 0.05:
            w = min(c - x, rng.uniform(0.25, 0.9))
            sag = 1.0 - 0.6 * math.sin(math.pi * (x + w / 2 - a) / (c - a))          # the corners stand higher than the middle
            h = min(RUIN_DROP + 0.8, max(0.0, h + rng.uniform(-0.45, 0.4)))
            top = h * sag
            if top > 0.05:
                if along_u:
                    b.box(Mm["wash"], x, x + w, v0, v1, z0, z0 + top)
                else:
                    b.box(Mm["wash"], u0, u1, x, x + w, z0, z0 + top)
            x += w


def gable_along(b, Mm, house):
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
                    void = False
                else:                                                            # B: a third of the leaves gone (half of those holes dark), some hanging. (No
                    # kit.weather here: a house on a sloping street knows one foot, not the ground along its wall, so a patch would hang in the wall.)
                    n = (k + house.seed) % 6
                    state = None if n in (0, 3) or house.ruin_b else "hang" if n == 4 else "shut"
                    void = n == 0
                kit.window(b, Mm, u, z, w, h, REVEAL, FRAME, state, rng, box=(moment == "A" and k in house.boxes), void=void)
            else:
                door(b, Mm, u, z, w, h, moment, wide=(kind == "store"))
        for face, (_fm, length) in faces.items():
            bands(builders[face], Mm, house, face, length, top=None if wall_top(house, moment) == house.eave else wall_top(house, moment))
        if house.lamp is not None:
            face, u, level = house.lamp
            kit.wall_lamp(builders[face], Mm, u, house.floor(level) + opening_size("store")[1] + 0.6)
        kit.downpipe(builders["front"], Mm, house.u0 + 0.12, wall_top(house, moment), foot=house.foot)
        top = kit.Builder(house.frame)
        if moment == "B" and house.ruin_b:
            ruin_top(top, Mm, house, rng)
        else:
            roof(top, Mm, house)
        for face, b in builders.items():
            b.objects("%s_%s_%s" % (house.tag, face, moment), smooth=("leaf", "geranium"), moment=moment)
        top.objects("%s_roof_%s" % (house.tag, moment), moment=moment)
