"""The houses of the mule court (look.py): white walls and weathered boards. The two stand with their low parts toward each other, so the sky and the sea stand between them.

    iwa     the low one under the hill: a slim gable with one deep arched window, and beside it a terrace that a stair of stone climbs to. She carries chairs to the best place
            to see the sea: the highest chair of the island on her terrace, one left on the landing, one without a seat yet in the niche under it
    masu    the tall one over the drop: a net loft of weathered boards on a white ground floor. In its open doors the bream of the festival hangs from two beams by two ropes,
            half of it painted; the ropes come down the wall to two cleats. A low wing with the door toward the gap

Numbers of a house stand in its own function; the parts of this court come first. Heights in metres over the floor of the court.
"""
import math

from mathutils import Matrix, Vector

import kit
from planhouse import panes
from parts import House, Opening, bars, beam, chimney, flags, foot, frame, gabled, leaf, plate, prism, slope, walls, window

TILE = (0.70, 0.41, 0.30)
UMBER, BLUE = (0.60, 0.40, 0.27), (0.21, 0.42, 0.62)
PANE = (0.27, 0.35, 0.45)                                               # a dark pane without a shine; the one deep window of each house opens on a room
LOOK = dict(iwa=((0.98, 0.92, 0.80), BLUE), masu=((0.98, 0.915, 0.785), UMBER))
WEATHERED = ((0.68, 0.61, 0.53), (0.61, 0.54, 0.46), (0.73, 0.67, 0.59))
LEAF = dict(iwa=("trim_leaf", (0.45, 0.66, 0.84)), masu=("timber_leaf", (0.88, 0.68, 0.48)))      # the leaves of the doors, lighter than the joinery and out of the shade map: they lie deep
BOARD = 0.17                                                            # the width of a board of a wall


# ---------------------------------------------------------------------------------------------------- walls
def wider(o, by):
    """The hole for an opening whose stone frame, `by` wide, is let into the wall. WHY: a frame laid on the wall leaves black under it in the shade map, which bleeds out round it."""
    return o._replace(w=o.w + 2 * by, h=o.h + by)


def reveal(h, o, by, proud=0.0):
    """The stone of an opening cut with `wider`: its jambs and its head, the whole depth of the hole."""
    b, m, half = h.on(o.face, o.out), h.M["stone"], o.w / 2
    top = o.spring if o.arch else o.z + o.h + by
    for s in (-1, 1):
        b.box(m, *sorted((o.u + s * half, o.u + s * (half + by + 0.004))), -proud, o.depth, o.z - 0.1, top)
    if not o.arch:
        b.box(m, o.u - half, o.u + half, -proud, o.depth, o.z + o.h, top + 0.004)
        return
    near, far = kit.arch_points(o.u, o.spring, half), kit.arch_points(o.u, o.spring, half + by + 0.004)
    for (ua, za), (uc, zc), (oa, ya), (oc, yc) in zip(near, near[1:], far, far[1:]):
        b.quad(m, [(ua, -proud, za), (oa, -proud, ya), (oc, -proud, yc), (uc, -proud, zc)])
        b.quad(m, [(ua, -proud, za), (uc, -proud, zc), (uc, o.depth, zc), (ua, o.depth, za)])


def board_leaf(h, o, light=0.32):
    """A door of one leaf of upright boards on three iron straps, with a ring to pull; panes `light` high over it and one broad step."""
    b, M, v = h.on(o.face, o.out), h.M, o.depth - 0.10
    a, c, top, n = o.u - o.w / 2, o.u + o.w / 2, o.z + o.h - light, 5
    panes(b, M, o.u, top, o.w, light, v, grid=(3, 1))
    b.box(M["timber"], a, c, v + 0.04, v + 0.06, o.z, top)
    for k in range(n):
        x, lift = a + (c - a) * k / n, 0.010 * (k % 2)
        b.box(M["door"], x + 0.006, x + (c - a) / n - 0.006, v - lift, v + 0.05, o.z, top)
    for z in (o.z + 0.30, o.z + 1.02, top - 0.28):
        b.box(M["iron"], a + 0.02, a + 0.68, v - 0.026, v, z - 0.03, z + 0.03)
        b.tube(M["iron"], (a + 0.68, v - 0.026, z), (a + 0.68, v, z), 0.05, n=10)
    ring = [(c - 0.13 + 0.05 * math.cos(t), v - 0.045, o.z + 1.05 + 0.05 * math.sin(t)) for t in (math.pi * k / 5 for k in range(11))]
    b.tube(M["iron"], (c - 0.13, v - 0.055, o.z + 1.10), (c - 0.13, v, o.z + 1.10), 0.018, n=6)
    rope(b, M["iron"], ring, 0.009)
    b.box(M["step"], a - 0.1, c + 0.1, -0.30, o.depth, o.z - 0.12, o.z + 0.02)
    b.box(M["step"], a - 0.3, c + 0.3, -0.31, 0.03, -0.2, o.z + 0.01)


def boarding(h, face, u0, u1, low, high, out, holes=(), thick=0.035):
    """A wall of upright weathered boards from u0 to u1, their faces `out` before the wall: `low` and `high` the heights of their ends, functions of u; `holes`: Openings left free."""
    if "weathered" not in h.M:
        h.M["weathered"] = [h.material("timber_weathered%d" % k, c) for k, c in enumerate(WEATHERED)]
    b, n = h.on(face), max(1, round((u1 - u0) / BOARD))
    edges = {round(u0 + (u1 - u0) * k / n, 4) for k in range(n + 1)}
    for o in holes:                                                        # the boards end at the sides of a hole
        for side in (o.u - o.w / 2, o.u + o.w / 2):
            edges = {e for e in edges if abs(e - side) > BOARD * 0.4 or e in (round(u0, 4), round(u1, 4))} | {round(side, 4)}
    edges = sorted(edges)
    for a, c in zip(edges, edges[1:]):
        mid, spans = (a + c) / 2, []
        z = min(low(a), low(c)) - h.rng.uniform(0.0, 0.03)
        for o in sorted((o for o in holes if abs(mid - o.u) < o.w / 2), key=lambda o: o.z):
            spans.append((z, o.z, False))
            z = o.z + o.h
        spans.append((z, None, True))
        mat, lift = h.M["weathered"][h.rng.choice((0, 0, 1, 2))], h.rng.uniform(0.0, 0.012)
        for z0, z1, last in spans:
            ends = (high(c), high(a)) if last else (z1, z1)
            if max(ends) - z0 > 0.04:
                plate(b, mat, [(a + 0.004, z0), (c - 0.004, z0), (c - 0.004, ends[0]), (a + 0.004, ends[1])], -out - lift, thick - out)


def rope(b, mat, points, r=0.022):
    """A rope through the points."""
    for p, q in zip(points, points[1:]):
        b.tube(mat, p, q, r, n=6)


def hung(p, q, sag, n=8):
    """The points of a rope from p to q that hangs `sag` under the straight line in its middle."""
    p, q = Vector(p), Vector(q)
    return [p.lerp(q, k / n) - Vector((0, 0, 4 * sag * (k / n) * (1 - k / n))) for k in range(n + 1)]


def shade_lamp(h, face, u, v, z, top):
    """A lamp under an enamel shade that hangs on its cord from `top`, the rim of the shade at z."""
    b, M = h.on(face), h.M
    M["lamp"], enamel = h.material("lamp_glass", kit.LAMP_GLASS), h.material("trim_enamel", (0.93, 0.90, 0.82))
    b.tube(M["iron"], (u, v, z + 0.14), (u, v, top), 0.010, n=5)
    b.tube(enamel, (u, v, z + 0.02), (u, v, z + 0.13), 0.20, n=16, r2=0.045)
    b.tube(M["trim"], (u, v, z), (u, v, z + 0.02), 0.205, n=16)
    b.sphere(M["lamp"], (u, v, z - 0.01), 0.075, subdiv=2)


def storm_lamp(h, face, u, v, z, top):
    """A storm lantern of a boat, hung by its bail from a hook at `top`: the tank, the glass between two side tubes, the chimney. z: the foot of the tank."""
    b, M = h.on(face), h.M
    M["lamp"], tin = h.material("lamp_glass", kit.LAMP_GLASS), h.material("trim_tin", (0.62, 0.24, 0.19))
    b.tube(tin, (u, v, z), (u, v, z + 0.09), 0.115, n=12)
    b.tube(M["lamp"], (u, v, z + 0.09), (u, v, z + 0.19), 0.060, n=12, r2=0.088)
    b.tube(M["lamp"], (u, v, z + 0.19), (u, v, z + 0.29), 0.088, n=12, r2=0.055)
    b.tube(tin, (u, v, z + 0.29), (u, v, z + 0.38), 0.080, n=12, r2=0.045)
    for s in (-1, 1):
        b.tube(tin, (u + s * 0.11, v, z + 0.05), (u + s * 0.11, v, z + 0.34), 0.013, n=6)
        b.tube(tin, (u + s * 0.11, v, z + 0.34), (u + s * 0.04, v, z + 0.37), 0.013, n=6)
        b.tube(M["iron"], (u + s * 0.11, v, z + 0.32), (u, v, z + 0.56), 0.008, n=5)
    b.tube(M["iron"], (u, v, z + 0.55), (u, v, top), 0.010, n=5)


# ---------------------------------------------------------------------------------------------------- the signs
def chair(h, face, at, turn, wood, seat=None, legs=0.46, size=1.12, splay=0.0, rungs=1, back=True):
    """A chair with its feet at `at` (u, v, z of `face`), its sitter looking out of the wall (-v) and turned by `turn` degrees. `legs`: the height of its seat, `splay`: how far each foot
    stands out from under it; `rungs`: the bars between its legs, a ladder on a high one; `seat`: the material of the weave, None while there is none; `back`: with its slats."""
    b = kit.Builder(h.frame @ h.matrix(face) @ Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4))
    w, d, t = 0.23, 0.21, 0.046
    for su in (-1, 1):
        for sv in (-1, 1):
            top = (su * w, sv * d, legs)
            beam(b, wood, (su * (w + splay), sv * (d + splay), 0.0), (top[0], top[1] + 0.001, legs), t, t)
        beam(b, wood, (su * w, d, legs - 0.02), (su * (w - 0.01), d + 0.10, legs + 0.60), t, t)
    for k in range(rungs):
        f = (k + 1) / (rungs + 1)
        s, z = splay * (1 - f), legs * f
        for sv in (-1, 1):
            b.box(wood, -w - s, w + s, sv * (d + s) - 0.017, sv * (d + s) + 0.017, z - 0.02, z + 0.02)
        for su in (-1, 1):
            b.box(wood, su * (w + s) - 0.017, su * (w + s) + 0.017, -d - s, d + s, z + 0.04, z + 0.08)
    for sv in (-1, 1):
        b.box(wood, -w, w, sv * d - 0.02, sv * d + 0.02, legs - 0.055, legs)
    for su in (-1, 1):
        b.box(wood, su * w - 0.02, su * w + 0.02, -d, d, legs - 0.055, legs)
    if seat:
        b.box(seat, -w - 0.02, w + 0.02, -d - 0.02, d + 0.02, legs - 0.012, legs + 0.03)
    if back:
        for z in (0.24, 0.40, 0.55):
            v = d + 0.10 * z / 0.60
            b.box(wood, -w, w, v - 0.015, v + 0.015, legs + z - 0.045, legs + z + 0.045)
    if legs > 1.0:                                                         # a high one has arms and a rest for the feet
        for su in (-1, 1):
            b.box(wood, su * w - 0.028, su * w + 0.028, -d - 0.04, d + 0.05, legs + 0.24, legs + 0.28)
            b.box(wood, su * w - 0.02, su * w + 0.02, -d - 0.01, -d + 0.03, legs, legs + 0.25)
        b.box(wood, -w - 0.06, w + 0.06, -d - 0.32, -d - 0.02, legs - 0.44, legs - 0.40)
    b.objects(h.name("chair"))


def bream(h, face, at, long, coat, raw, pale, line, slings, top):
    """The bream of the festival, carved in wood, its middle at `at`, its nose to -u: painted from the nose to a ragged edge past its middle, bare wood behind. `coat`, `raw`, `pale`: the
    materials of the paint, of the wood and of what is drawn on the paint. It hangs from `top` over its middle by ropes of the material `line` round it at `slings` along it."""
    b = kit.Builder(h.frame @ h.matrix(face) @ Matrix.Translation(at))
    body, ring, n = 0.80 * long, 12, 18

    def half(t):
        """(the height over the axis, that under it, half the thickness) at t from the nose (0) to the root of the tail (1)."""
        swell = math.sin(math.pi * min(1.0, 0.04 + 0.96 * t) ** 0.70)
        return max(0.075, 0.30 * long * swell ** 0.75) * (1 if t > 0 else 0.4), max(0.065, 0.20 * long * swell ** 0.85) * (1 if t > 0 else 0.4), max(0.035, 0.095 * long * swell)

    def point(t, k):
        a = 2 * math.pi * k / ring
        up, down, thick = half(t)
        return Vector((-long / 2 + body * t, -thick * math.cos(a), (up if math.sin(a) > 0 else down) * math.sin(a)))
    painted = [0.60 + 0.05 * ((k * 5) % 3 - 1) for k in range(ring)]
    for i in range(n):
        for k in range(ring):
            t0, t1 = i / n, (i + 1) / n
            low = math.sin(2 * math.pi * (k + 0.5) / ring) < -0.4
            mat = raw if t0 >= painted[k] else (pale if low else coat)
            b.quad(mat, [point(t0, k), point(t0, k + 1), point(t1, k + 1), point(t1, k)][::-1])
    b.quad(coat, [point(0.0, k) for k in range(ring)])
    x = -long / 2 + body
    plate(b, raw, [(x - 0.06, -0.06), (x + 0.10 * long, -0.17 * long), (x + 0.20 * long, -0.21 * long), (x + 0.13 * long, 0.0), (x + 0.21 * long, 0.23 * long), (x + 0.10 * long, 0.18 * long),
                   (x - 0.06, 0.07)], -0.022, 0.022)                       # the tail
    crest = [(-long / 2 + body * t, half(t)[0]) for t in (0.24, 0.36, 0.48, 0.60, 0.72, 0.84)]
    for (xa, za), (xc, zc), grow, more in zip(crest, crest[1:], (0.06, 0.13, 0.14, 0.12, 0.09), (0.13, 0.14, 0.12, 0.09, 0.03)):
        plate(b, coat if xc < 0.06 else raw, [(xa, za - 0.05), (xc, zc - 0.05), (xc, zc + more), (xa + 0.02, za + grow)], -0.018, 0.018)     # the fin of the back
    plate(b, raw, [(0.10 * long, -0.13 * long), (0.22 * long, -0.10 * long), (0.23 * long, -0.20 * long)], -0.015, 0.015)
    for side in (-1, 1):
        def on(u, z):
            """The point of the side of the body at (u, z), a little proud."""
            up, down, thick = half((u + long / 2) / body)
            return Vector((u, side * (thick * math.sqrt(max(0.0, 1 - (z / (up if z > 0 else down)) ** 2)) + 0.008), z))
        eye = on(-0.36 * long, 0.055 * long)
        b.tube(pale, eye, eye + Vector((0, side * 0.014, 0)), 0.052 * long / 1.75 * 1.2, n=12)
        b.tube(h.M["iron"], eye, eye + Vector((0, side * 0.022, 0)), 0.030 * long / 1.75 * 1.2, n=10)
        gill = [on(-0.25 * long + 0.05 * long * math.cos(a), 0.15 * long * math.sin(a)) for a in (math.radians(d) for d in range(-75, 76, 15))]
        rope(b, pale, gill, 0.014)
        for i, u in enumerate((-0.165, -0.095, -0.025)):                       # the scales that are done
            for z in ((-0.045, 0.045, 0.135) if i % 2 == 0 else (0.0, 0.09, 0.17)):
                rope(b, pale, [on(u * long + 0.032 * long * math.cos(a), z * long + 0.036 * long * math.sin(a)) for a in (math.radians(d) for d in range(-80, 81, 20))], 0.009)
        plate(b, pale, [(-0.205 * long, -0.015 * long), (-0.15 * long, 0.005 * long), (-0.10 * long, -0.015 * long), (-0.075 * long, -0.055 * long), (-0.085 * long, -0.10 * long), (-0.13 * long, -0.085 * long)], *sorted((side * 0.165, side * 0.185)))
    for x in slings:                                                       # a rope round the body at each of these places, up to `top`
        t = (x + long / 2) / body
        up, down, thick = half(t) if t < 1 else (0.10, 0.09, 0.05)
        ring_ = [Vector((x, (thick + 0.02) * math.cos(a), ((up if math.sin(a) > 0 else down) + 0.02) * math.sin(a))) for a in (math.pi * k / 8 for k in range(17))]
        rope(b, line, ring_)
        rope(b, line, [Vector((x, 0, up + 0.02)), Vector((x, 0, top))], 0.024)
    b.objects(h.name("bream"), smooth=(coat.name, raw.name, pale.name))


def boot(h, face, at, turn, coat, sole, fallen=False):
    """A sea boot, its heel at `at`, its toe to -v turned by `turn` degrees: the shaft with its rim, a round toe, a dark sole with a heel; `fallen`: it lies on its side."""
    m = h.frame @ h.matrix(face) @ Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    if fallen:
        m = m @ Matrix.Translation((0, 0, 0.085)) @ Matrix.Rotation(math.radians(90), 4, "Y")
    b = kit.Builder(m)
    b.tube(coat, (0, 0, 0.07), (0, 0.01, 0.36), 0.072, n=14, r2=0.086)
    b.tube(sole, (0, 0.01, 0.345), (0, 0.01, 0.37), 0.090, n=14)
    b.sphere(coat, (0, 0, 0.085), 0.074, subdiv=2)
    b.tube(coat, (0, 0, 0.09), (0, -0.17, 0.075), 0.074, n=14, r2=0.066)
    b.sphere(coat, (0, -0.18, 0.078), 0.074, subdiv=2)
    outline = [(0.080 * math.cos(t), (-0.18 if math.sin(t) < 0 else 0.0) + 0.082 * math.sin(t)) for t in (2 * math.pi * k / 16 for k in range(16))]
    prism(b, sole, outline, 0.0, 0.026)
    b.box(sole, -0.066, 0.066, -0.05, 0.075, -0.018, 0.004)
    b.objects(h.name("boot"), smooth=(coat.name,))


# ---------------------------------------------------------------------------------------------------- the two houses
def iwa(h):
    M, b = h.M, h.on("front")
    left, join, top = h.u0, 0.10, 2.75                                     # the terrace, where the gable starts, the terrace's floor
    mid = (join + h.u1) / 2
    entrance = Opening("front", "door", mid + 0.05, 0.14, 0.95, 2.22, depth=0.36)
    hero = Opening("front", "window", mid, 3.02, 1.20, 1.95, arch=True, depth=1.70)
    side = Opening("end0", "window", 0.3, 3.0, 0.9, 1.9, depth=0.2, out=left - join)
    road = Opening("end1", "window", -0.85, 3.15, 0.75, 1.15, depth=0.28)            # toward the road that comes down from the church
    gabled(h, (join, h.u1, 0.0, h.d), 4.7, 40.0, 0.36, False, [wider(entrance, 0.16), wider(hero, 0.22), side, road], 0.36)
    # the terrace: a block of the wall with the stair cut into it, a clear step behind the gable
    set_back = 0.26
    wide, landing, well = 0.95, 1.30, left + 0.98
    cut = lambda u0, u1, v0, v1, z0, z1: (Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((u1 - u0, v1 - v0, z1 - z0, 1.0)), 0.0)
    low = Opening("end0", "window", 0.2, 1.05, 0.6, 0.75, depth=0.28)
    walls(h, [low], (left, join + 0.08, set_back, h.d, h.foot - 0.6, top + 0.82), more=[cut(left + 0.2, join + 1.0, set_back + 0.2, h.d - 0.2, top, 9.0), cut(left + 0.2, well, -0.5, 2.3, landing, 9.0)])
    window(h, low, panes=(2, 2))
    window(h, road, shutters="open")
    house = h.on("house")
    house.box(M["step"], well, join, set_back + 0.1, h.d - 0.2, top - 0.05, top + 0.015)
    n = 8
    for k in range(n):
        house.box(M["step"], left + 0.2, well, set_back + 0.18 + 0.23 * k, 2.4, landing - 0.1, landing + (top - landing) * (k + 1) / n)
    for u0, u1, v0, v1 in ((left - 0.04, left + 0.24, set_back - 0.04, h.d + 0.04), (well - 0.02, join, set_back - 0.04, set_back + 0.24)):
        house.box(M["stone"], u0, u1, v0, v1, top + 0.80, top + 0.88)
    # the first flight, open to the court, and the landing with a niche under it
    niche = Opening("front", "niche", (left + well) / 2, 0.0, 0.66, 1.02, arch=True, depth=0.75, out=wide)
    walls(h, [niche], (left, well, -wide, set_back + 0.08, h.foot - 0.6, landing - 0.06))
    b.box(M["step"], left - 0.03, well + 0.02, -wide - 0.03, set_back + 0.19, landing - 0.06, landing)
    n, start = 7, 0.18
    go = (start - well) / (n - 1)
    for k in range(n - 1):
        u1, z = start - go * k, landing * (k + 1) / n
        b.box(M["wash"], well, u1 - 0.01, -wide, set_back + 0.02, z - landing / n - 0.052 if k else -0.5, z - 0.05)
        b.box(M["step"], u1 - go - 0.02, u1 + 0.02, -wide - 0.03, set_back + 0.02, z - 0.055, z)
    # the chairs
    straw = h.material("cloth_straw", (0.90, 0.72, 0.42))
    bare = h.material("timber_bare", (0.74, 0.58, 0.40))
    chair(h, "house", (-0.90, 1.02, top), -58.0, M["trim"], straw, legs=1.72, size=1.18, splay=0.15, rungs=5)      # it looks out to sea
    chair(h, "house", (left + 0.30, -0.64, landing), -28.0, M["trim"], straw, size=0.94)
    for u, z, weave in ((-0.98, 1.52, straw), (-0.27, 1.20, None)):         # two on their pegs, one waits for its seat
        chair(h, "house", (u, set_back - 0.32, z), 0.0, M["trim"], weave, size=0.95)
        for s in (-1, 1):
            house.tube(bare, (u + s * 0.13, set_back + 0.02, z + 0.86), (u + s * 0.13, set_back - 0.15, z + 0.89), 0.022, n=8)
    chair(h, "house", (niche.u + 0.02, -0.60, 0.0), 8.0, bare, None, size=0.95, back=False)
    # the deep window and the room behind it, which its own light fills in the evening (directions.py lights)
    v = 0.41
    room = h.material("cloth_room", (0.90, 0.70, 0.47))
    b.box(room, hero.u - 0.6, hero.u + 0.6, hero.depth - 0.03, hero.depth - 0.01, hero.z, hero.z + hero.h)
    b.box(M["timber"], hero.u - 0.6, hero.u + 0.6, v, hero.depth, hero.z - 0.01, hero.z + 0.02)
    shade_lamp(h, "front", hero.u, 0.95, 4.42, hero.z + hero.h + 0.06)     # its cord ends in the ceiling
    bars(b, M, hero.u, hero.z, hero.w, hero.spring - hero.z, v, (2, 3))
    r = hero.w / 2
    linen = h.material("cloth_linen", (0.95, 0.92, 0.86), both=True)
    for s in (-1, 1):                                                      # two curtains drawn aside behind the panes
        side_, inner = hero.u + s * r, hero.u + s * r * 0.45
        pts = [(inner, hero.spring + r * 0.80), (inner + s * 0.02, hero.spring - 0.30), (hero.u + s * r * 0.66, hero.spring - 0.75), (hero.u + s * r * 0.60, hero.z)]
        for k, ((ua, za), (uc, zc)) in enumerate(zip(pts, pts[1:])):
            for i in range(4):                                             # in four folds
                fa, fc = i / 4, (i + 1) / 4
                deep = v + 0.012 + 0.010 * (i % 2)
                b.quad(linen, [(ua + (side_ - ua) * fa, deep, za), (uc + (side_ - uc) * fa, deep, zc), (uc + (side_ - uc) * fc, v + 0.022 - 0.010 * (i % 2), zc), (ua + (side_ - ua) * fc, v + 0.022 - 0.010 * (i % 2), za)][::-s])
    for u0, u1, z0, z1 in ((hero.u - r, hero.u - r + 0.07, hero.z, hero.spring), (hero.u + r - 0.07, hero.u + r, hero.z, hero.spring), (hero.u - r, hero.u + r, hero.spring - 0.05, hero.spring + 0.05),
                           (hero.u - r, hero.u + r, hero.z, hero.z + 0.12), (hero.u - 0.035, hero.u + 0.035, hero.z, hero.z + hero.h - 0.02)):
        b.box(M["trim"], u0, u1, v - 0.09, v, z0, z1)
    arc = kit.arch_points(hero.u, hero.spring, r - 0.04, n=12)
    for (ua, za), (uc, zc) in zip(arc, arc[1:]):
        b.tube(M["trim"], (ua, v - 0.04, za), (uc, v - 0.04, zc), 0.05, n=6)
    reveal(h, hero._replace(depth=0.46), 0.22, 0.006)
    b.box(M["sill"], hero.u - r - 0.24, hero.u + r + 0.24, -0.13, 0.46, hero.z - 0.09, hero.z)
    # the way out to the terrace
    window(h, side, panes=(2, 4), sill=False, surround=None)
    # the door under a canopy of boards
    leaf(h, entrance)
    reveal(h, entrance, 0.16)
    M["old"] = h.material("timber_weathered", WEATHERED[0])
    c0, c1, high, out = entrance.u - 0.78, entrance.u + 0.78, 2.84, 0.74
    for k in range(4):
        va, vc = -out * k / 4, -out * (k + 1) / 4 - 0.05
        za, zc = high - 0.26 * k / 4, high - 0.26 * (k + 1) / 4 - 0.02
        beam(b, M["old"], (c0, (va + vc) / 2, (za + zc) / 2), (c1, (va + vc) / 2, (za + zc) / 2), 0.25, 0.04)
    for u in (c0 + 0.16, c1 - 0.16):
        beam(b, M["timber"], (u, 0.0, high - 0.08), (u, -out, high - 0.33), 0.07, 0.07)
        beam(b, M["timber"], (u, 0.0, high - 0.62), (u, -out + 0.16, high - 0.29), 0.06, 0.06)
    shade_lamp(h, "front", entrance.u, -0.40, 2.45, 2.66)
    foot(h, "front", start + 0.02, h.u1, [(entrance.u - 0.66, entrance.u + 0.66)])
    foot(h, "end0", -h.d / 2, h.d / 2)
    foot(h, "end1", -h.d / 2, h.d / 2)
    flags(h, start + 0.1, h.u1, 1.0)


def masu(h):
    M, b = h.M, h.on("front")
    left, join, jetty, floor = h.u0, 0.85, 0.20, 2.92                       # the tall body, how far its loft stands out over the court, the loft's floor
    mid, back = (left + join) / 2, 0.25
    loft = Opening("front", "loft", mid, 3.42, 1.86, 1.74, depth=1.60)
    store = Opening("front", "window", -1.52, 1.12, 1.00, 1.30, depth=0.28)
    sea = Opening("end0", "window", 0.35, 3.75, 1.10, 1.50, depth=0.26)
    small = [Opening("end0", "window", -1.0, 1.25, 0.60, 0.75, depth=0.28), Opening("back", "window", mid * -1.0, 3.75, 0.90, 1.40, depth=0.28)]
    eave, pitch, over = 5.7, 40.0, 0.45
    top = gabled(h, (left, join, 0.0, h.d), eave, pitch, over, False, [loft, wider(store, 0.13), sea] + small, 0.52)
    tilt = math.tan(math.radians(pitch))
    roof_at = lambda u: top - abs(u - mid) * tilt - 0.01
    # the loft of boards
    boarding(h, "front", left, join, lambda u: floor - 0.02, roof_at, jetty, [loft])
    wall = eave + over * tilt - 0.02
    boarding(h, "end0", -h.d / 2, h.d / 2 + jetty, lambda u: floor - 0.02, lambda u: wall, 0.035, [sea])
    boarding(h, "end1", -h.d / 2 - jetty, h.d / 2, lambda u: 3.0, lambda u: wall, 0.035 + join - h.u1)
    b.box(M["timber"], left, join, -jetty, 0.02, floor - 0.02, floor + 0.04)
    for k in range(7):
        u = left + 0.09 + k * (join - left - 0.18) / 6
        b.box(M["timber"], u - 0.06, u + 0.06, -jetty - 0.05, 0.05, floor - 0.18, floor - 0.02)
    a, c, z0, z1 = loft.u - loft.w / 2, loft.u + loft.w / 2, loft.z, loft.z + loft.h
    inner, far = h.material("timber_loft", (0.62, 0.46, 0.32)), h.material("timber_far", (0.84, 0.64, 0.43))
    for box in ((a, a + 0.02, -jetty, loft.depth, z0, z1), (c - 0.02, c, -jetty, loft.depth, z0, z1), (a, c, -jetty, loft.depth, z1 - 0.02, z1),
                (a, c, -jetty, loft.depth, z0, z0 + 0.03)):
        b.box(inner, *box)
    for k in range(10):                                                    # the boards of its back wall, two posts before them
        b.box(far, a + 0.186 * k + 0.004, a + 0.186 * (k + 1) - 0.004, loft.depth - 0.05 - 0.008 * (k % 2), loft.depth - 0.01, z0, z1)
    for u in (a + 0.50, c - 0.50):
        b.box(inner, u - 0.05, u + 0.05, loft.depth - 0.16, loft.depth - 0.05, z0, z1)
    for u0, u1, za, zc in ((a - 0.13, a, z0 - 0.13, z1 + 0.15), (c, c + 0.13, z0 - 0.13, z1 + 0.15), (a, c, z1, z1 + 0.15), (a, c, z0 - 0.13, z0)):
        b.box(M["trim"], u0, u1, -jetty - 0.07, -jetty + 0.02, za, zc)
    for s, hinge in ((-1, a - 0.12), (1, c + 0.12)):                        # its two leaves, folded back
        leaf = Matrix.Translation((hinge, -jetty - 0.07, 0.0)) @ Matrix.Rotation(-s * math.radians(20.0), 4, "Z")
        for k in range(4):
            b.cube(M["trim"], leaf @ Matrix.Translation((s * (0.075 + 0.145 * k), 0.0, (z0 + z1) / 2)), (0.137, 0.035, loft.h))
        for z in (z0 + 0.25, z1 - 0.25):
            b.cube(M["trim"], leaf @ Matrix.Translation((s * 0.29, -0.03, z)), (0.54, 0.03, 0.12))
    # the bream on its two ropes
    line, reach = h.material("rope_line", (0.93, 0.86, 0.70)), 0.80
    coat, raw, pale = h.material("geranium_bream", (0.90, 0.36, 0.28)), h.material("timber_lime", (0.86, 0.72, 0.52)), h.material("cloth_pale", (0.98, 0.92, 0.80))
    middle = Vector((loft.u + 0.02, -0.62, 4.06))
    bream(h, "front", middle, 1.78, coat, raw, pale, line, (-0.44, 0.40), z1 + 0.20 - middle.z)
    for s, cleat in ((-1, -0.42), (1, 0.02)):
        u = loft.u + s * 0.42
        b.box(M["timber"], u - 0.07, u + 0.07, -reach, 0.0, z1 + 0.17, z1 + 0.33)
        b.tube(M["iron"], (u - 0.09, -0.62, z1 + 0.13), (u + 0.09, -0.62, z1 + 0.13), 0.075, n=10)
        b.tube(M["iron"], (u - 0.09, -0.40, z1 + 0.13), (u + 0.09, -0.40, z1 + 0.13), 0.06, n=10)
        rope(b, line, [(u, -0.62, z1 + 0.20), (u, -0.42, z1 + 0.19)] + hung((u, -0.40, z1 + 0.13), (cleat, -0.12, 1.22), 0.13), 0.020)
        b.box(M["iron"], cleat - 0.13, cleat + 0.13, -0.13, -0.09, 1.18, 1.22)
        b.box(M["iron"], cleat - 0.03, cleat + 0.03, -0.10, 0.0, 1.16, 1.24)
        for k in range(3):                                                 # what is left of the rope, hung on the cleat
            rope(b, line, [(cleat + (0.07 + 0.018 * k) * math.sin(t), -0.10 - 0.025 * k, 1.20 - (0.24 + 0.03 * k) * (1 - math.cos(t)) / 2 * 1.5) for t in (2 * math.pi * i / 16 for i in range(17))], 0.02)
    # the store window: a net with its corks hung up behind the sill
    v = store.depth - 0.05
    panes(b, M, store.u, store.z, store.w, store.h, v + 0.02, grid=(2, 3))
    cord, cork = h.material("rope_net", (0.88, 0.80, 0.62)), h.material("geranium_cork", (0.90, 0.48, 0.26))
    x0, x1, zt, drop = store.u - store.w / 2, store.u + store.w / 2, store.z + store.h, 0.86
    for k in range(-7, 16):
        for s in (-1, 1):
            p0, p1 = Vector((x0 + k * 0.125, v - 0.035, zt)), Vector((x0 + k * 0.125 + s * drop, v - 0.035, zt - drop))
            lo, hi = sorted(((x0 - p0.x) / (p1.x - p0.x), (x1 - p0.x) / (p1.x - p0.x)))
            lo, hi = max(0.0, lo), min(1.0, hi)
            if hi - lo > 0.05:
                b.tube(cord, p0.lerp(p1, lo), p0.lerp(p1, hi), 0.008, n=4)
    for k in range(6):
        b.sphere(cork, (x0 + 0.09 + k * 0.164, v - 0.05, zt - drop - 0.015 * (k % 2)), 0.045, subdiv=2)
    reveal(h, store, 0.13, 0.02)
    b.box(M["sill"], x0 - 0.2, x1 + 0.2, -0.12, store.depth, store.z - 0.09, store.z)
    # the sides over the sea
    k = h.on("end0")
    window(h, sea, panes=(3, 3), surround=None, sill=False)
    for u0, u1, za, zc in ((sea.u - 0.68, sea.u - 0.55, sea.z - 0.12, 5.38), (sea.u + 0.55, sea.u + 0.68, sea.z - 0.12, 5.38), (sea.u - 0.55, sea.u + 0.55, 5.25, 5.38), (sea.u - 0.68, sea.u + 0.68, sea.z - 0.12, sea.z)):
        k.box(M["trim"], u0, u1, -0.09, 0.02, za, zc)
    for o in small:
        window(h, o, panes=(2, 3) if o.h > 1 else (2, 2))
    # the low wing with the door
    fall, edge, low = math.radians(28.0), h.u1 + 0.34, 2.52
    high = low + (edge - join) * math.tan(fall)
    entrance = Opening("front", "door", 1.70, 0.14, 0.95, 2.20, depth=0.30, out=-back)
    cut = Matrix.Translation((edge, 0, low + 0.03)) @ Matrix.Rotation(fall, 4, "Y") @ Matrix.Translation((0, 0, 5)) @ Matrix.Diagonal((20, 40, 10, 1))
    walls(h, [wider(entrance, 0.16)], (join - 0.05, h.u1, back, h.d - 0.3, h.foot - 0.6, high + 0.3), more=[(cut, 0.0)])
    slope(h.on("house"), M, (edge, back - 0.5, low), (edge, h.d, low), (join, h.d, high), (join, back - 0.5, high), full=True)
    r = h.on("house")
    for v in (back - 0.42, back - 0.02):
        beam(r, M["timber"], (edge - 0.1, v, low - 0.04), (join, v, high - 0.12), 0.09, 0.13)
    board_leaf(h, entrance)
    reveal(h, entrance, 0.16, 0.04)
    storm_lamp(h, "front", 0.55, -0.15, 1.98, floor - 0.02)
    chimney(h, h.chimney["u"], h.chimney["v"], h.chimney["side"], h.chimney["top"], foot=2.4, cap="house")
    # his boots, just taken off, one fallen over
    rubber, sole = h.material("geranium_boot", (0.90, 0.66, 0.22)), h.material("rope_sole", (0.24, 0.20, 0.18))
    boot(h, "front", (2.58, back - 0.16, 0.02), -24.0, rubber, sole)
    boot(h, "front", (2.44, back - 0.42, 0.0), -118.0, rubber, sole, fallen=True)
    foot(h, "front", left, join, [])
    foot(h, "front", join, h.u1, [(entrance.u - 0.64, entrance.u + 0.64)], base=-back)
    flags(h, left + 0.1, h.u1, 1.05)


def build_house(tag, frame_):
    wash, trim = LOOK[tag]
    h = House(tag, frame_, wash, trim, tile=TILE, seed=len(tag))
    h.dark_panes(PANE)
    h.M["door"] = h.material(*LEAF[tag])
    dict(iwa=iwa, masu=masu)[tag](h)
    h.finish()
