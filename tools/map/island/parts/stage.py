"""The stage of the festival on the quay (docs/DESIGN.md 8.9; spec.STAGE): Suzu sings on it in the evening. It stands before the houses, its back to them, open to the sea.

Two meshes of one place: `whole`, in every state before the storm, and `broken`, in the storm night, whatever was changed: a few posts, a piece of the deck and what the sea threw
against the houses. The town file holds each once with the mask of its states (town/__init__.py), so neither a thing nor a flag decides between them.

Both are made in the stage's own frame: u east, v north from the middle of the deck, w up from the quay.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from .blocks import tone

S = spec.STAGE
HALF_U, HALF_V, DECK = 0.5 * S["size"][0], 0.5 * S["size"][1], S["deck"]
PLANK, POST = tone(P["wood"], 1.25), tone(P["wood"], 1.05)
RED, CREAM, INDIGO = (0.80, 0.26, 0.22), (0.95, 0.90, 0.78), (0.20, 0.34, 0.56)
SEA, FOAM, MOON = (0.32, 0.54, 0.68), (0.86, 0.90, 0.88), (1.0, 0.98, 0.88)
IRON = (0.22, 0.23, 0.24)
LANTERN = (1.0, 0.85, 0.5)


def on_stage(u, v, w):
    """The point of the island's axes at (u, v, w) of the stage's frame."""
    return S["c"][0] + u, S["c"][1] + v, spec.QUAY_Z + w


def timber(m, u, v, w, size, colour, turn=0.0, tilt=None):
    """A box of `size` whose middle is at (u, v, w)."""
    m.box(on_stage(u, v, w), size, turn, colour, tilt=tilt)


def cloth(m, a, b, c, d, colour):
    """A piece of cloth between four points of the stage's frame, seen from both sides."""
    q = [on_stage(*p) for p in (a, b, c, d)]
    m.quad(*q, colour)
    m.quad(*q[::-1], colour)


def bar(m, a, b, r, colour, r1=None, n=8):
    m.tube(on_stage(*a), on_stage(*b), r, r if r1 is None else r1, colour, n=n)


def post_places():
    """(u, v) of the four corner posts, the front ones (toward the sea) first."""
    u, v = HALF_U - S["inset"], HALF_V - S["inset"]
    return (-u, -v), (u, -v), (-u, v), (u, v)


# ---------------------------------------------------------------------------------------------------- before the storm

def deck(m):
    """The planks along the stage on their frame, the legs, and the two steps at the west end."""
    n, thick = S["planks"], S["plank"]
    deep = 2 * HALF_V / n
    with m.part("wood", False):
        for k in range(n):
            timber(m, 0.015 * (k % 3 - 1), -HALF_V + (k + 0.5) * deep, DECK - 0.5 * thick, (2 * HALF_U + 0.06, deep - 0.012, thick), tone(PLANK, (1.0, 0.93, 1.05, 0.97)[k % 4]))
        for v in (-HALF_V + 0.06, HALF_V - 0.06):
            timber(m, 0.0, v, DECK - thick - 0.06, (2 * HALF_U, 0.08, 0.12), POST)
        for u in (-HALF_U + 0.06, 0.0, HALF_U - 0.06):
            for v in (-HALF_V + 0.10, HALF_V - 0.10):
                timber(m, u, v, 0.5 * (DECK - thick), (0.10, 0.10, DECK - thick), tone(POST, 0.85))
        for side in (-1, 1):                                       # the board round the ends of the planks, over the cloth
            timber(m, side * (HALF_U + 0.045), 0.0, DECK - 0.05, (0.03, 2 * HALF_V + 0.10, 0.11), tone(PLANK, 0.8))
            timber(m, 0.0, side * (HALF_V + 0.035), DECK - 0.05, (2 * HALF_U + 0.12, 0.03, 0.11), tone(PLANK, 0.8))
        tread, wide, middle = S["steps"]
        for k in (1, 2):                                           # each step a box under a tread that stands out over it
            high = k * DECK / 3
            timber(m, -HALF_U - (2.5 - k) * tread, middle, 0.5 * high - 0.02, (tread, wide - 0.08, high - 0.04), tone(PLANK, 0.75))
            timber(m, -HALF_U - (2.5 - k) * tread - 0.02, middle, high - 0.02, (tread + 0.04, wide, 0.04), PLANK)


def pleats(m, a, b, top, long, count, colours, role="trim", hem=0.0):
    """Cloth hung along the level line from a to b (u, v), its top at `top`, `long` high: `count` panels of `colours` in turn, each bellied outward to the right of the line; `hem`: how much
    lower the middle of each panel hangs than its edges."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    out = np.array([along[1], -along[0]])
    parts = 4
    with m.part(role, False):
        for k in range(count):
            for j in range(parts):
                ends = []
                for f in (j / parts, (j + 1) / parts):
                    belly = math.sin(math.pi * f)
                    p = a + (b - a) * (k + f) / count
                    foot = p + out * 0.05 * belly
                    ends.append(((*p, top), (*foot, top - long - hem * belly)))
                (t0, f0), (t1, f1) = ends
                cloth(m, f0, f1, t1, t0, colours[k % len(colours)])


def backdrop(m):
    """The painted cloth behind the singer: the night over a sea in three waves with the full moon, in soft folds between the back posts."""
    u1, v = HALF_U - S["inset"] - 0.06, HALF_V - S["inset"]
    foot, top = DECK + 0.02, S["high"] - 0.12
    columns = 32

    def fold(u, w):
        return v - 0.03 * math.sin(9.0 * u) * math.sin(math.pi * (w - foot) / (top - foot))      # flat where it is tied, at the rail and at the batten

    def waves(u):
        """The heights at which one colour ends and the next begins, from the foot up."""
        rows = [foot]
        for k, (level, colour) in enumerate(zip((0.32, 0.62, 0.92), (SEA, tone(SEA, 0.85), tone(SEA, 0.7)))):
            crest = foot + level + 0.07 * abs(math.sin(2.6 * u + 1.1 * k)) ** 1.5
            rows += [crest, crest + 0.045]
        return rows + [0.5 * (rows[-1] + top), top]
    colours = (SEA, FOAM, tone(SEA, 0.8), FOAM, tone(SEA, 0.62), FOAM, INDIGO, INDIGO)
    with m.part("trim", False):
        for k in range(columns):
            ua, ub = (-u1 + 2 * u1 * j / columns for j in (k, k + 1))
            for lo_a, hi_a, lo_b, hi_b, colour in zip(waves(ua), waves(ua)[1:], waves(ub), waves(ub)[1:], colours):
                cloth(m, (ua, fold(ua, lo_a), lo_a), (ub, fold(ub, lo_b), lo_b), (ub, fold(ub, hi_b), hi_b), (ua, fold(ua, hi_a), hi_a), colour)
        timber(m, 0.0, v, DECK + 0.03, (2 * u1 + 0.02, 0.09, 0.06), POST)      # the batten that holds its hem
        cu, cw, r = S["moon"]                                     # the moon, sewn on in front of the folds
        rim = [(cu + r * math.cos(t), v - 0.035, cw + r * math.sin(t)) for t in np.linspace(0.0, 2.0 * math.pi, 25)]
        for p, q in zip(rim, rim[1:]):
            m.tri(on_stage(cu, v - 0.035, cw), on_stage(*p), on_stage(*q), MOON)


def paper_lamp(m, u, v, w):
    """A paper lantern hung from (u, v, w) by a cord: a barrel of paper between two caps."""
    rings = ((0.0, 0.07), (0.05, 0.115), (0.14, 0.135), (0.23, 0.115), (0.28, 0.07))
    x, y, z = on_stage(u, v, w - 0.44)
    with m.part("lit", False):
        for (h0, r0), (h1, r1) in zip(rings, rings[1:]):
            m.cyl((x, y), r0, r1, z + h0, z + h1, LANTERN, n=12, cap=False, e=0.9)
    with m.part("iron", False):
        bar(m, (u, v, w), (u, v, w - 0.14), 0.006, IRON, n=4)
        for h in (-0.02, 0.28):
            m.cyl((x, y), 0.075, 0.075, z + h, z + h + 0.02, IRON, n=12)
            m.quad(*[(x + 0.05 * a, y + 0.05 * b, z + h) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))], IRON)


def horn(m, u, v, w, way):
    """A loudspeaker of the fair: an iron horn that points along `way` (radians from east), a little down."""
    d = np.array([math.cos(way) * 0.96, math.sin(way) * 0.96, -0.2])
    p = np.array([u, v, w])
    grey = (0.62, 0.64, 0.60)
    with m.part("iron", False):
        bar(m, p - 0.12 * d, p + 0.02 * d, 0.06, tone(grey, 0.8), n=10)
        for (a, r0), (b, r1) in (((0.02, 0.035), (0.20, 0.075)), ((0.20, 0.075), (0.32, 0.18))):
            m.tube(on_stage(*(p + a * d)), on_stage(*(p + b * d)), r0, r1, grey, n=12, cap=False)
            m.tube(on_stage(*(p + b * d)), on_stage(*(p + a * d)), r1 * 0.96, r0 * 0.96, tone(grey, 0.45), n=12, cap=False)      # its inside


def microphone(m):
    """The stand at the front of the deck, where the voice goes."""
    u, v = S["microphone"]
    with m.part("iron", False):
        m.cyl(on_stage(u, v, 0.0)[:2], 0.13, 0.11, spec.QUAY_Z + DECK, spec.QUAY_Z + DECK + 0.025, IRON, n=14)
        bar(m, (u, v, DECK), (u, v, DECK + 1.22), 0.012, tone(IRON, 1.6))
        bar(m, (u, v, DECK + 1.20), (u, v + 0.09, DECK + 1.27), 0.018, IRON)
        bar(m, (u, v + 0.09, DECK + 1.27), (u, v + 0.15, DECK + 1.31), 0.028, tone(IRON, 2.6), 0.022, n=10)


def flower_tubs(m, rng):
    """A tub of flowers on each front corner of the deck."""
    for side in (-1, 1):
        u, v = side * (HALF_U - 0.42), -HALF_V + 0.24
        x, y, z = on_stage(u, v, DECK)
        with m.part("wood", False):
            m.cyl((x, y), 0.13, 0.16, z, z + 0.20, tone(POST, 0.9), n=12)
        with m.part("foliage", False):
            m.blob(np.array([x, y, z + 0.25]), 0.17, 0.6, (0.40, 0.56, 0.30), rng)
        with m.part("flower", False):
            for k in range(9):
                t = 2.4 * k
                r = 0.05 + 0.012 * k
                m.blob(np.array([x + r * math.cos(t), y + r * math.sin(t), z + 0.36 - 0.35 * r]), 0.035, 0.8, ((0.92, 0.34, 0.28), (0.97, 0.93, 0.85), (0.95, 0.74, 0.28))[k % 3], rng)


def whole(m):
    """The stage as the festival has it."""
    high, side = S["high"], S["post"]
    u, v = HALF_U - S["inset"], HALF_V - S["inset"]
    deck(m)
    with m.part("wood", False):
        for pu, pv in post_places():
            timber(m, pu, pv, 0.5 * high, (side, side, high), POST)
            timber(m, pu, pv, high + 0.02, (side + 0.05, side + 0.05, 0.04), tone(POST, 0.8))
        for pv in (-v, v):
            timber(m, 0.0, pv, high - 0.10, (2 * u, 0.07, 0.10), tone(POST, 0.95))
        for pu in (-u, u):
            timber(m, pu, 0.0, high - 0.10, (0.07, 2 * v, 0.10), tone(POST, 0.95))
    skirt = DECK - S["plank"] - 0.01
    pleats(m, (-HALF_U - 0.02, -HALF_V - 0.02), (HALF_U + 0.02, -HALF_V - 0.02), skirt, skirt - 0.06, 14, (RED, CREAM))
    pleats(m, (HALF_U + 0.02, -HALF_V - 0.02), (HALF_U + 0.02, HALF_V), skirt, skirt - 0.06, 10, (RED, CREAM))
    pleats(m, (-HALF_U - 0.02, HALF_V), (-HALF_U - 0.02, -HALF_V - 0.02), skirt, skirt - 0.06, 10, (RED, CREAM))
    pleats(m, (HALF_U + 0.02, HALF_V + 0.02), (-HALF_U - 0.02, HALF_V + 0.02), skirt, skirt - 0.06, 14, (CREAM, RED))
    pleats(m, (-u, -v - 0.06), (u, -v - 0.06), high - 0.06, 0.34, 9, (CREAM, RED), hem=0.10)
    pleats(m, (u + 0.06, -v), (u + 0.06, v), high - 0.06, 0.22, 6, (RED, CREAM), hem=0.08)
    pleats(m, (-u - 0.06, v), (-u - 0.06, -v), high - 0.06, 0.22, 6, (RED, CREAM), hem=0.08)
    backdrop(m)
    for k in range(S["lanterns"]):
        paper_lamp(m, -u + 2 * u * (k + 0.5) / S["lanterns"], -v, high - 0.38)
    with m.part("iron", False):                                    # what holds the horns on the posts
        for pu in (-u, u):
            bar(m, (pu, -v, high), (pu, -v - 0.02, high + 0.13), 0.022, IRON)
    horn(m, -u, -v - 0.02, high + 0.16, math.radians(-115.0))
    horn(m, u, -v - 0.02, high + 0.16, math.radians(-65.0))
    microphone(m)
    flower_tubs(m, np.random.default_rng(S["seed"]))
    with m.collider(), m.part("wood", True):
        timber(m, 0.0, 0.0, 0.5 * DECK - 0.1, (2 * HALF_U, 2 * HALF_V, DECK + 0.2), POST)
        tread, wide, middle = S["steps"]
        for k in (1, 2):
            timber(m, -HALF_U - (2.5 - k) * tread, middle, k * DECK / 6 - 0.1, (tread, wide, k * DECK / 3 + 0.2), POST)
        for pu, pv in post_places():
            timber(m, pu, pv, 0.5 * (DECK + high), (side, side, high - DECK), POST)
        timber(m, 0.0, v, 0.5 * (DECK + high), (2 * u, 0.06, high - DECK), POST)           # the painted cloth stops a body: behind it the deck ends


# ---------------------------------------------------------------------------------------------------- the storm night

def snapped(m, u, v, high, lean, way):
    """A post broken off `high` metres along it, leaning `lean` degrees toward `way` (radians from east) in its iron shoe, torn wood standing at the break."""
    d = np.array([math.cos(way) * math.sin(math.radians(lean)), math.sin(way) * math.sin(math.radians(lean)), math.cos(math.radians(lean))])
    foot, top = np.array([u, v, 0.0]), np.array([u, v, 0.0]) + high * d
    r = 0.5 * S["post"] * math.sqrt(2.0)
    with m.part("wood", False):
        bar(m, foot, top, r, POST, n=4)
        timber(m, u, v, 0.06, (0.24, 0.24, 0.12), IRON)
        for k, (du, dv, more) in enumerate(((-0.03, 0.01, 0.15), (0.025, -0.01, 0.07))):
            base = top + (du, dv, -0.03)
            bar(m, base, base + more * d, 0.028, tone(PLANK, 1.2 - 0.1 * k), 0.012, n=4)
    with m.collider(), m.part("wood", True):
        bar(m, foot, top, r, POST, n=4)


def broken(m):
    """What the storm night has left of it. Wood lies toward the houses, as the waves came from the sea; nothing lies on the way along the quay."""
    B = S["broken"]
    for (pu, pv), (high, lean, way) in zip(post_places(), B["posts"]):
        snapped(m, pu, pv, high, lean, math.radians(way))
    # the back of the deck: some planks still on the frame, let down on one side
    u0, u1, v0, v1, low, top = B["deck"]
    slope = math.atan2(top - low, u1 - u0)
    n = B["planks"]
    with m.part("wood", False):
        for k in range(n):
            long = (u1 - u0) / math.cos(slope) * (1.0, 0.82, 0.95, 0.7, 0.9)[k % 5]
            v = v0 + (v1 - v0) * (k + 0.5) / n
            mid = 0.5 * long                                                              # all of them reach the stones; the short ones are broken off at the high end
            timber(m, u1 - mid * math.cos(slope), v, low + mid * math.sin(slope) - 0.5 * S["plank"], (long, (v1 - v0) / n - 0.015, S["plank"]), tone(PLANK, (0.95, 0.85, 1.0, 0.9, 0.8)[k % 5]), tilt=(slope, 0.0))
        for v in (v0 + 0.06, v1 - 0.06):
            timber(m, u0 + 0.06, v, 0.5 * (top - 0.05), (0.10, 0.10, top - 0.05), tone(POST, 0.85))
        timber(m, u0 + 0.06, 0.5 * (v0 + v1), top - 0.11, (0.08, v1 - v0, 0.12), POST)
        for v in np.linspace(v0 + 0.3, v1 - 0.3, 2):                                      # the joists under them, seen where planks are short
            timber(m, u0 + 0.5 * (u1 - u0), v, 0.5 * (low + top) - S["plank"] - 0.045, ((u1 - u0) / math.cos(slope), 0.07, 0.09), POST, tilt=(slope, 0.0))
        for k, (u, v, long, turn, lift, slant) in enumerate(B["boards"]):                 # the loose planks: where, how long, how turned, the height they lie at, their slant (degrees)
            shade, t = tone(PLANK, 0.8 + 0.06 * (3 * k % 5)), math.radians(turn)
            timber(m, u, v, 0.5 * S["plank"] + lift, (long, 0.23, S["plank"]), shade, t, (math.radians(slant), 0.0))
            for off, more in ((-0.07, 0.16), (0.035, 0.09)):                              # one end is torn: two tongues of wood, longer and shorter
                d = 0.5 * long + 0.5 * more - 0.01
                timber(m, u + d * math.cos(t) - off * math.sin(t), v + d * math.sin(t) + off * math.cos(t), 0.5 * S["plank"] + lift, (more, 0.07, 0.6 * S["plank"]), tone(shade, 1.2), t)
        bar(m, B["beam"][0], B["beam"][1], 0.06, tone(POST, 0.95), n=4)
    with m.collider(), m.part("wood", True):
        a, b, c, d = (u0, v0), (u1, v0), (u1, v1), (u0, v1)
        m.quad(on_stage(*a, top), on_stage(*b, low), on_stage(*c, low), on_stage(*d, top), POST)
        m.quad(on_stage(*a, 0.0), on_stage(*a, top), on_stage(*d, top), on_stage(*d, 0.0), POST)
        for p, q in ((a, b), (c, d)):
            m.quad(on_stage(*p, 0.0), on_stage(*q, 0.0), on_stage(*q, top if q[0] == u0 else low), on_stage(*p, top if p[0] == u0 else low), POST)
    pleats(m, (u0 - 0.02, v1), (u0 - 0.02, v0), top - 0.06, top - 0.12, 6, (RED, CREAM))      # what is left of the striped skirt, on the piece of the deck
    torn_cloth(m)
    wet_stripes(m)
    for u, v, turn, press in B["lanterns"]:
        fallen_lantern(m, u, v, math.radians(turn), press)
    horn(m, *B["horn"], math.radians(150.0))


def torn_cloth(m):
    """The painted cloth, torn off its beam: gathered at the head of the one tall post it hangs in deep folds, the wind in it, its hem torn off on the slant; a part of the moon and one wave of the sea are left."""
    pu, pv = post_places()[2]
    high, lean, way = S["broken"]["posts"][2]
    a, way = math.radians(lean), math.radians(way)
    head = np.array([pu + math.cos(way) * math.sin(a) * high, pv + math.sin(way) * math.sin(a) * high, math.cos(a) * high - 0.12])
    tears = (0.0, 0.03, 0.05, 0.36, 0.31, 0.12, 0.08, 0.05, 0.07, 0.22, 0.45, 0.48, 0.20, 0.14, 0.16, 0.02, 0.06)      # how much shorter each thread of the hem is

    def point(g, f, before=0.0):
        """The place on the cloth `g` (0 the post .. 1 the free edge) across and `f` (0 .. 1) down, `before` it toward the sea."""
        k = g * (len(tears) - 1)
        i = min(int(k), len(tears) - 2)
        short = tears[i] + (k - i) * (tears[i + 1] - tears[i])
        spread = 0.16 + 0.95 * f ** 0.6
        fold = 0.045 * (0.2 + 0.8 * f) * math.sin(2.0 * math.pi * 3.0 * g + 0.8)
        return head + (0.06 + spread * g, -0.05 - before + fold + 0.22 * f * f * g, -f * (1.75 - 0.75 * g - short) - 0.28 * g * g)
    across, down = 2 * (len(tears) - 1), 14
    wave = 9
    with m.part("trim", False):
        for j in range(across):
            for i in range(down):
                colour = INDIGO if i < wave else FOAM if i == wave else SEA
                ga, gb, fa, fb = j / across, (j + 1) / across, i / down, (i + 1) / down
                cloth(m, point(ga, fb), point(gb, fb), point(gb, fa), point(ga, fa), colour)
        rim = [(0.60 + 0.30 * math.cos(t), 0.36 + 0.20 * math.sin(t)) for t in np.linspace(0.0, 2.0 * math.pi, 21)]
        for (g0, f0), (g1, f1) in zip(rim, rim[1:]):
            for r0, r1 in ((0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0)):           # in rings, so that it follows the folds
                q = [point(0.60 + (g - 0.60) * r, 0.36 + (f - 0.36) * r, 0.035) for g, f, r in ((g0, f0, r1), (g1, f1, r1), (g1, f1, r0), (g0, f0, r0))]
                cloth(m, *q, MOON)


def wet_stripes(m):
    """A length of the striped cloth on the stones, soaked: nearly flat, in a few long soft folds, its stripes along it."""
    u, v, turn = S["broken"]["stripes"]
    ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    long, wide, along, across = 1.7, 0.72, 24, 12

    def point(i, j):
        a, b = long * (i / along - 0.5), wide * (j / across - 0.5)
        b = b * (0.88 + 0.12 * math.sin(3.1 * a + 0.6)) + 0.05 * math.sin(2.4 * a)        # drawn in here and there, never straight
        a += 0.05 * math.sin(7.0 * b)
        rim = 0.0 if i in (0, along) or j in (0, across) else 1.0
        return u + ca * a - sa * b, v + sa * a + ca * b, 0.012 + rim * 0.014 * (1.0 + math.sin(17.0 * b + 2.2 * a))
    with m.part("trim", False):
        for i in range(along):
            for j in range(across):
                cloth(m, point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1), tone((RED, CREAM)[j // 2 % 2], 0.78))


def fallen_lantern(m, u, v, turn, press):
    """A paper lantern on its side, wet and pressed flat to the share `press` of its height, with its two black rings."""
    rings = ((-0.15, 0.07), (-0.10, 0.12), (0.0, 0.135), (0.10, 0.12), (0.15, 0.07))
    n = 12

    def point(a, r, k):
        t = 2.0 * math.pi * k / n
        return on_stage(u + a * math.cos(turn) - r * math.cos(t) * math.sin(turn), v + a * math.sin(turn) + r * math.cos(t) * math.cos(turn), press * (0.135 + r * math.sin(t)))
    with m.part("cloth", False):
        for (a0, r0), (a1, r1) in zip(rings, rings[1:]):
            for k in range(n):
                m.quad(point(a0, r0, k), point(a1, r1, k), point(a1, r1, k + 1), point(a0, r0, k + 1), tone(CREAM, 0.95))
    with m.part("iron", False):
        for a in (-0.165, 0.145):
            for k in range(n):
                m.quad(point(a, 0.075, k), point(a + 0.02, 0.075, k), point(a + 0.02, 0.075, k + 1), point(a, 0.075, k + 1), IRON)
                m.tri(point(a, 0.0, 0), point(a, 0.075, k), point(a, 0.075, k + 1), IRON)
                m.tri(point(a + 0.02, 0.0, 0), point(a + 0.02, 0.075, k + 1), point(a + 0.02, 0.075, k), IRON)


def lights():
    """The light of the paper lanterns on the deck and on the singer, as harbour.town_lamps gives a lamp: (x, y, z, range, intensity, flicker, the states it is dark in)."""
    u, v, w, reach, strength = S["light"]
    return [(*on_stage(u, v, w), reach, strength, 0.04, ("noon", "storm"))]
