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
from island import spec


REVEAL = 0.22                      # how far a window lies back in the wall (the harbour's)
FRAME = 0.08                       # the flat frame round a window, of the wall's tone
WIN = (0.9, 1.3)                   # a window's width and height
SILL = 1.0                         # a window's sill over its floor
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed
DOOR_H = 2.15
RUIN_DROP = 1.0                    # B, a house whose roof fell: how far under the eave its walls stand whole, their heads broken over that


class PlanHouse:
    """A house of the plan (`p`: its numbers in plan.py, named `tag`) and its look, built in `moments`: `wash` the wall, `trim` its one contrast of hue (door, shutters: DESIGN 6.12), `openings`
    a list of (face, kind, u, level) with kind 'window', 'door' or 'store' (a wide door of planks), level the floor over the pad it opens from (0: the pad)
    or 'square' (the threshold on the market square, spec.SQUARE_Z); `boxes`: the windows that carry a box of geraniums in A (their index in `openings`);
    `lamp`: (face, u, level) of a lantern on an iron arm over a door of that level; `tile` the roof's colour (None: the harbour's terracotta, kit.TERRACOTTA);
    `streets`: {face: level} of a face whose street lies under the pad (the square): its base course stands on that street and a string course marks the pad;
    `dormers`: the u of each dormer on the front and the back slopes (dormer_places); `shutters`: whether its windows have shutters."""

    def __init__(self, tag, p, wash, trim, seed, openings, boxes=(), lamp=None, moments=("A", "B"), tile=None, dormers=(), shutters=True, streets=None):
        self.tag, self.wash, self.trim, self.seed, self.moments = tag, wash, trim, seed, moments
        self.openings, self.boxes, self.lamp, self.tile, self.dormers, self.shutters = openings, boxes, lamp, tile, dormers, shutters
        self.streets = streets or {}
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
    of the harbour (kit.TERRACOTTA: one terracotta of a middle value, a lighter ridge); B is A after twelve winters (kit.faded)."""
    def of(colour):
        return colour if moment == "A" else kit.faded(colour)
    key = "%s_%s" % (house.tag, moment)
    return dict(paint=kit.flat("paint", kit.PAINT), casing=kit.flat("casing", kit.PAINT), glass=kit.flat("glass", kit.GLASS), void=kit.flat("glass_void", kit.VOID),
                stone=kit.flat("stone", kit.STONE), iron=kit.flat("iron", kit.IRON), iron_grey=kit.flat("iron_grey", kit.IRON_GREY),
                pot=kit.flat("pot", kit.POT),
                step=kit.flat("step", kit.STEP),
                wash=kit.flat("wash_" + key, of(house.wash)), tone=kit.flat("wash_tone_" + key, kit.lighter(of(house.wash))),
                trim=kit.flat("trim_" + key, of(house.trim)), door=kit.flat("door_" + key, of(house.trim)),
                roof=kit.flat("tile_" + key, tile(house, moment)),
                roof_under=kit.flat("roof_under_market", kit.ROOF_UNDER, both=True), ridge=kit.flat("tile_ridge_" + key, ridge(house, moment)),
                **mouldings(key, house.wash, moment))


def mouldings(key, wash, moment):
    """The materials of the mouldings of DESIGN 6.12 on a wall of `wash` (spec.PLAIN), named for `key`: the light stone base course, the string course
    and the cornice a step lighter than the wall, the painted shadow under the eave, the quoins, the white of the window frames and the stone sills."""
    def of(colour):
        return colour if moment == "A" else kit.faded(colour)
    P = spec.PLAIN
    return dict(base=kit.flat("base_course_" + key, of(P["base"]["colour"])),
                course=kit.flat("wash_course_" + key, of(kit.lighter(wash))), cornice=kit.flat("wash_cornice_" + key, of(kit.lighter(wash))),
                eave=kit.flat("wash_eave_" + key, of(tuple(c * P["eave"]["value"] for c in wash))),
                quoin=kit.flat("wash_quoin_" + key, of(kit.lighter(wash, 0.5))),
                frame=kit.flat("casing_white", P["frame"]), sill=kit.flat("stone_sill", kit.STONE))


def quay_look(tag):
    """The colours of a hand-made building of the quay (spec.QUAY_LOOK, DESIGN 6.12): its wall, its roof (None: walked, flat), its trim of the clear
    colours of spec.PLAIN, and whether its windows have shutters."""
    wall, roof, trim, shutters = spec.QUAY_LOOK[tag]
    P = spec.PLAIN
    return P["walls"][wall], None if roof is None else P["roofs"][roof], P["trims"][trim], shutters


def tile(house, moment):
    """The colour of a house's roof: its own (spec.PLAIN roofs, DESIGN 6.12), or the harbour's terracotta; in B weathered."""
    if house.tile is None:
        return kit.TERRACOTTA[moment]
    return house.tile if moment == "A" else kit.faded(house.tile)


def ridge(house, moment):
    """The ridge's cap: the harbour's, or a step lighter than the house's own roof (the one line on the roof)."""
    return kit.TERRACOTTA_RIDGE if house.tile is None else kit.lighter(tile(house, moment), 0.2)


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


def eave_faces(house):
    """The faces a roof's eave runs along: all four under a hip or a mansard, the front and the back under a gable along the front, the ends under one across it."""
    if house.kind in ("hip", "mansard"):
        return ("front", "back", "end0", "end1")
    return ("front", "back") if house.along else ("end0", "end1")


def bands(b, Mm, house, face, length, top=None, doors=()):
    """The mouldings of a face (DESIGN 6.12, spec.PLAIN): a light stone base course from under the ground to `base` h over the pad, a string course at
    each floor over it, quoins at both ends, long and short in turn, and along an eave a simple cornice of steps over a band of the soft shadow under it. `top`: the height a broken head stands
    whole to (B), with no cornice on it. `doors`: the doors of the face (from, to, the sill, the head), where the base course ends."""
    P = spec.PLAIN
    a, c = -length / 2, length / 2
    B, C, Q = P["base"], P["course"], P["quoin"]
    head = house.eave if top is None else top
    street = house.floor(house.streets[face]) if face in house.streets else house.pad
    kit.base_course(b, Mm["base"], a - B["out"], c + B["out"], B["out"], house.foot - 0.3, street + B["h"], doors)
    if street < house.pad:                                                  # (a base course of 3.7 m up to the pad read as a blank brown wall over the square)
        b.box(Mm["course"], a - C["out"], c + C["out"], -C["out"], 0.0, house.pad - C["h"] / 2, house.pad + C["h"] / 2)
    for level in range(1, house.storeys):
        z = house.floor(level)
        if z + C["h"] < head:
            b.box(Mm["course"], a - C["out"], c + C["out"], -C["out"], 0.0, z - C["h"] / 2, z + C["h"] / 2)
    for s, edge in ((-1, a), (1, c)):
        z, k = house.pad + B["h"] + Q["gap"], 0
        while z + Q["h"] < head - 0.3:
            reach = Q["long"] if k % 2 == 0 else Q["short"]
            b.box(Mm["quoin"], min(edge, edge - s * reach), max(edge, edge - s * reach), -Q["out"], 0.0, z, z + Q["h"])
            z += Q["h"] + Q["gap"]
            k += 1
    if top is None and face in eave_faces(house):
        b.box(Mm["eave"], a, c, -0.004, 0.0, house.eave - P["eave"]["h"], house.eave)
        kit.cornice(b, dict(Mm, paint=Mm["cornice"]), length + 0.02, house.eave, steps=P["cornice"])


def roof(b, Mm, house, moment):
    """The roof as the plan builds it (its collider), by its kind: a gable with its ridge along the front (below), or across it, a hipped roof or a
    mansard (houses.hipped); then the chimney of the plan and the dormers of the look."""
    if house.kind == "gable" and not house.along:
        gable_across(b, Mm, house)
    elif house.kind in ("hip", "mansard"):
        hip(b, Mm, house)
    else:
        gable_along(b, Mm, house)
    chimney(b, Mm, house)
    for face in ("front", "back"):
        fm, _length = house.faces()[face]
        d = kit.Builder(house.frame @ fm)
        for u in house.dormers:
            dormer(d, Mm, house, u)
        d.objects("%s_dormers_%s_%s" % (house.tag, face, moment), moment=moment)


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


def mansard_inset(house):
    """How far a mansard's lower slopes move each side in, and how high they rise (spec.PLAIN roof mansard; houses.hip_rise)."""
    M = spec.PLAIN["roof"]["mansard"]
    return M["low"] / math.tan(math.radians(M["steep"])), M["low"]


def hip(b, Mm, house):
    """A hipped roof (houses.hipped): four slopes from the eave at the overhang's edge up to a ridge |w - d| / 2 each way along the longer side; a mansard
    first rises on four steep slopes to its break and stands its hip on the smaller rectangle there."""
    over, d, h, w = house.over, house.d, house.eave, house.w
    top = house.ridge
    a, c, f, k = house.u0 - over, house.u1 + over, -over, d + over
    if house.kind == "mansard":
        inset, low = mansard_inset(house)
        lower = [(a, f), (c, f), (c, k), (a, k)]
        upper = [(a + inset, f + inset), (c - inset, f + inset), (c - inset, k - inset), (a + inset, k - inset)]
        for i in range(4):
            j = (i + 1) % 4
            slab(b, Mm, [(*lower[i], h), (*lower[j], h), (*upper[j], h + low), (*upper[i], h + low)])
        b.box(Mm["ridge"], a + inset - 0.04, c - inset + 0.04, f + inset - 0.04, k - inset + 0.04, h + low, h + low + 0.12)   # the curb at the break
        a, c, f, k, h = a + inset, c - inset, f + inset, k - inset, h + low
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


def slope_z(house, v):
    """The height of the roof over the front's slope at v (in from the front wall), for a gable along the front, a hip or a mansard: the slopes rise from the
    eave at the overhang's edge (v = -over) to the ridge over the middle of the depth."""
    over, h = house.over, house.eave
    if house.kind == "mansard":
        inset, low = mansard_inset(house)
        if v <= -over + inset:
            return h + low * (v + over) / inset
        return min(house.ridge, h + low + (house.ridge - h - low) * (v + over - inset) / (house.d / 2 + over - inset))
    return min(house.ridge, h + (house.ridge - h) * (v + over) / (house.d / 2 + over))


def v_at(house, z):
    """Where the front's slope reaches the height z (slope_z, which rises with v), by halving."""
    lo, hi = -house.over, house.d / 2
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if slope_z(house, mid) < z else (lo, mid)
    return (lo + hi) / 2


def dormer_tops(house):
    """(v of its face, z of its sill, z of its eaves, z of its ridge) of a dormer on the front's slope (spec.PLAIN dormer): its face stands where the slope is
    `sill` over the eave less its window's sill, so the dormer sits low on the slope and its little gable stays under the ridge."""
    D = spec.PLAIN["dormer"]
    vf = v_at(house, house.eave + D["sill"])
    zs = slope_z(house, vf) + 0.12
    ze = zs + D["h"] + 0.15
    return vf, zs, ze, ze + (D["w"] / 2 + D["cheek"]) * 0.75


def dormer_places(house):
    """The u of the dormers of a house (DESIGN 6.12): one for every `every` bays of the front's windows, spread evenly where the slope is wide enough at the
    height of their little roofs (a hip's slope narrows toward the ridge), none on a gable across the front (its slopes look to the ends)."""
    if house.kind == "gable" and not house.along:
        return ()
    D = spec.PLAIN["dormer"]
    bays = len({round(u, 2) for face, kind, u, _level in house.openings if face == "front"})
    _vf, _zs, _ze, zr = dormer_tops(house)
    half = house.w / 2 - 0.3 - (v_at(house, zr) + house.over if house.kind != "gable" else 0.0)    # a hip's ends rise at the same pitch as its front
    room = 2 * half - (D["w"] + 2 * D["cheek"])
    if room < 0 or zr > house.ridge - 0.1:
        return ()
    n = max(1, bays // D["every"])
    while n > 1 and room < (n - 1) * (D["w"] + 2 * D["cheek"] + 0.6):
        n -= 1
    return tuple((k - (n - 1) / 2) * (room / max(n - 1, 1)) if n > 1 else 0.0 for k in range(n))


def dormer(b, Mm, house, u):
    """A dormer on the slope over a face: its front a wall of the wash with a window of white panes, its cheeks back to where they meet the slope, a little
    gable roof of the house's tile over it, its ridge running back into the slope."""
    D = spec.PLAIN["dormer"]
    vf, zs, ze, zr = dormer_tops(house)
    half = D["w"] / 2 + D["cheek"]
    v_back = v_at(house, zr)
    b.box(Mm["wash"], u - half, u + half, vf, max(v_back, vf + 0.3), slope_z(house, vf) - 0.3, ze)
    tri = [(u - half, vf, ze), (u + half, vf, ze), (u, vf, zr)]
    b.quad(Mm["wash"], tri)                                                # in this order it looks out of the face (-v)
    out = 0.12
    slab(b, Mm, [(u - half - out, vf - out, ze - 0.02), (u, vf - out, zr), (u, v_back, zr), (u - half - out, v_back, ze - 0.02)])
    slab(b, Mm, [(u + half + out, v_back, ze - 0.02), (u, v_back, zr), (u, vf - out, zr), (u + half + out, vf - out, ze - 0.02)])
    panes(b, Mm, u, zs, D["w"], D["h"], vf - 0.08)                       # in front of the white surround
    b.box(Mm["stone"], u - D["w"] / 2 - 0.06, u + D["w"] / 2 + 0.06, vf - 0.08, vf, zs - 0.06, zs)
    b.box(Mm["frame"], u - D["w"] / 2 - 0.06, u + D["w"] / 2 + 0.06, vf - 0.05, vf, zs, zs + D["h"] + 0.06)


def panes(b, Mm, u, z, w, h, v):
    """A window of many panes (DESIGN 6.12) at v (its glass's face), from z to z + h, w wide: white bars (Mm["frame"], spec.PLAIN panes across and up) round
    each pane, and the glass of each row of panes leaning back a little more than the one under it (spec.PLAIN tilt), so that from the street the rows
    mirror the sky from the horizon up: a gradient of the moment's sky over the window."""
    P = spec.PLAIN
    cols, rows = P["panes"]
    bar = 0.045
    pw, ph = (w - bar * (cols + 1)) / cols, (h - bar * (rows + 1)) / rows
    for r in range(rows):
        lean = Matrix.Rotation(-math.radians(P["tilt"] * r), 4, "X")
        for c_ in range(cols):
            pu = u - w / 2 + bar + pw / 2 + c_ * (pw + bar)
            pz = z + bar + ph / 2 + r * (ph + bar)
            b.cube(Mm["glass"], Matrix.Translation((pu, v + 0.02, pz)) @ lean, (pw + 0.004, 0.02, ph + 0.004))
    for k in range(cols + 1):
        x = u - w / 2 + k * (pw + bar)
        b.box(Mm["frame"], x, x + bar, v - 0.03, v + 0.02, z, z + h)
    for k in range(rows + 1):
        zz = z + k * (ph + bar)
        b.box(Mm["frame"], u - w / 2, u + w / 2, v - 0.03, v + 0.02, zz, zz + bar)


def window(b, Mm, u, z, w, h, state, rng, box=False, void=False):
    """A window of a plain house (DESIGN 6.12): at the back of its hole the glass of many panes in white bars (panes), or in B a dark hole (`void`); a
    stone sill (spec.PLAIN sill), a flat frame of the wall's tone round the hole, the house's shutters (kit.shutters) as `state` says, and a box of
    geraniums when `box`."""
    S = spec.PLAIN["sill"]
    if void:
        b.box(Mm["void"], u - w / 2, u + w / 2, REVEAL - 0.02, REVEAL + 0.02, z, z + h)
    else:
        panes(b, Mm, u, z, w, h, REVEAL - 0.04)
    b.box(Mm["sill"], u - w / 2 - S["past"], u + w / 2 + S["past"], -S["out"], REVEAL, z - S["h"], z)
    for (u0, u1, z0, z1) in ((u - w / 2 - FRAME, u - w / 2, z, z + h + FRAME), (u + w / 2, u + w / 2 + FRAME, z, z + h + FRAME), (u - w / 2, u + w / 2, z + h, z + h + FRAME)):
        b.box(Mm["tone"], u0, u1, -0.006, 0.0, z0, z1)
    kit.shutters(b, Mm, u, z, w, h, REVEAL, FRAME, state, rng)
    if box:
        kit.flower_box(b, Mm, u, z)


def chimney(b, Mm, house):
    """The chimney of the plan (houses.house), low and square, of the wash's tone under a cap of the ridge's tile."""
    ch = house.chimney
    if ch is None:
        return
    half = ch["side"] / 2
    b.box(Mm["tone"], ch["u"] - half, ch["u"] + half, ch["v"] - half, ch["v"] + half, house.eave, ch["top"] - 0.08)
    b.box(Mm["ridge"], ch["u"] - half - 0.08, ch["u"] + half + 0.08, ch["v"] - half - 0.08, ch["v"] + half + 0.08, ch["top"] - 0.08, ch["top"])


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
    slab over its underside with its edges all round, a lighter cap along the ridge, the gables of the wall under it."""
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
    for v, s in ((0.005, 1), (d - 0.005, -1)):                             # and the front and the back up to the underside of the slope, which passes over them higher than the eave;
        pts = [(house.u0, v, h - 0.05), (house.u1, v, h - 0.05), (house.u1, v, h + e), (house.u0, v, h + e)]      # from inside the wall: two edges that only meet let the sky through
        b.quad(Mm["wash"], pts if s > 0 else pts[::-1])                    # in this order a face looks to -v


def build_house(house):
    """A house in both moments. B (twelve years on, the house shut): the wash, the trim and the doors faded, the shutters shut or gone (timber in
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
                    state = None if not house.shutters else "shut" if (k + house.seed) % 5 == 3 else "open"
                    void = False
                else:                                                            # B: a third of the leaves gone (half of those holes dark), some hanging. (No
                    # kit.weather here: a house on a sloping street knows one foot, not the ground along its wall, so a patch would hang in the wall.)
                    n = (k + house.seed) % 6
                    state = None if n in (0, 3) or house.ruin_b or not house.shutters else "hang" if n == 4 else "shut"
                    void = n == 0
                window(b, Mm, u, z, w, h, state, rng, box=(moment == "A" and k in house.boxes), void=void)
            else:
                door(b, Mm, u, z, w, h, moment, wide=(kind == "store"))
        for face, (_fm, length) in faces.items():
            doors = [(u - w / 2, u + w / 2, z, z + h) for f, kind, u, z, w, h in placed if f == face and kind != "window"]
            bands(builders[face], Mm, house, face, length, None if wall_top(house, moment) == house.eave else wall_top(house, moment), doors)
        if house.lamp is not None:
            face, u, level = house.lamp
            g = house.floor(level) + opening_size("store")[1] + 0.6
            kit.wall_lamp(builders[face], Mm, u, g)
            builders[face].box(Mm["iron"], u - 0.06, u + 0.06, -0.035, 0.05, g - 0.62, g - 0.38)      # the plate the arm is bolted to the wall by
        kit.downpipe(builders["front"], Mm, house.u0 + 0.12, wall_top(house, moment), foot=house.foot)
        top = kit.Builder(house.frame)
        if moment == "B" and house.ruin_b:
            ruin_top(top, Mm, house, rng)
        else:
            roof(top, Mm, house, moment)
        for face, b in builders.items():
            b.objects("%s_%s_%s" % (house.tag, face, moment), moment=moment)
        top.objects("%s_roof_%s" % (house.tag, moment), moment=moment)
