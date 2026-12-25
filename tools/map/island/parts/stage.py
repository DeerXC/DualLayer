"""The stage of the festival (docs/DESIGN.md 8.9; spec.STAGE): two workboats moored before the quay, the old lug sail of the outer one behind a floor of planks on the inner one, and the
public in boats of its own round it (spec.STAGE_PUBLIC).

The boats, the floor and the gangway stand in every state before the storm; the storm night has what is left of them, whatever was changed (spec.STAGE_STORM). The sail has three looks
(src/scene/SceneData.h Sail): half hoisted while the stage is made ready, up and lit with the public before it, lowered on its yard. What the lamps behind the sail light is kept apart as
(its colour, whether that colour is its own, its mesh): it has one share of light of its own (src/render/Models.h SetSailLight).

The stage's own frame: s along the two boats toward the quay, n toward the public, z over the water.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P, Mesh
from ..terrain import quay_face
from .blocks import tone
from .boats import FLOOR, hull_section, lofted_hull, rope
from .wreck import set_down, turned

S, PUBLIC, STORM = spec.STAGE, spec.STAGE_PUBLIC, spec.STAGE_STORM
TURN = math.radians(S["turn"])
N = np.array([math.cos(TURN), math.sin(TURN)])          # toward the public
D = np.array([-math.sin(TURN), math.cos(TURN)])         # along the boats, toward the quay
ALONG = TURN + 0.5 * math.pi                            # the way of D
DECK = S["deck"]
PLANK, POST = tone(P["wood"], 1.25), tone(P["wood"], 1.05)
INSIDE, HEMP, IRON, LANTERN = tone(P["wood"], 1.1), (0.62, 0.53, 0.38), (0.22, 0.23, 0.24), (1.0, 0.85, 0.5)
PAPER, CANVAS = (0.90, 0.85, 0.73), (0.80, 0.66, 0.44)
CLOTH = np.array([0.88, 0.58, 0.26])                    # linear: the ochre cloth with the lamp behind it
DIM = np.array([0.85, 1.05, 1.35])                      # how fast each channel leaves where the cloth is darker
SAIL_CELLS = dict(up=(48, 36), half=(24, 44))                                   # along the yard, down
SAIL_STEPS = 44                                         # tones of the light on the cloth, each a material


def on_stage(s, n, z):
    """The point of the island's axes at (s, n, z) of the stage's frame."""
    x, y = np.array(S["c"]) + s * D + n * N
    return float(x), float(y), float(z)


def quay_top(x, y):
    """The height of the quay's stone at (x, y): the coping stands a lip over the paving."""
    q = spec.QUAY_STONE
    return spec.QUAY_Z + (q["lip"] if y < quay_face(x) - q["front"] + q["coping"] else 0.0)


# ---------------------------------------------------------------------------------------------------- the lanterns

def lantern_paper(m, top, r, bright=1.0, lit=True):
    """The paper of a lantern of the radius `r` that hangs with its upper cap at `top`, a barrel: `lit`, or plain paper."""
    rings = ((0.0, 0.5), (0.2, 0.9), (0.5, 1.0), (0.8, 0.9), (1.0, 0.5))
    with m.part("lit" if lit else "cloth", False):
        for (h0, r0), (h1, r1) in zip(rings, rings[1:]):
            m.cyl(top[:2], r * r0, r * r1, top[2] - 2.5 * r * (1 - h0), top[2] - 2.5 * r * (1 - h1), tone(LANTERN, bright) if lit else PAPER, n=10, cap=False, e=0.9 if lit else 0.0)


def caps(m, top, r):
    """The two black caps of a lantern and the cord it hangs by."""
    with m.part("iron", False):
        for z in (top[2], top[2] - 2.5 * r):
            ring = [(top[0] + 0.52 * r * math.cos(k * math.pi / 4), top[1] + 0.52 * r * math.sin(k * math.pi / 4)) for k in range(8)]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                m.quad((*a, z - 0.012), (*b, z - 0.012), (*b, z + 0.012), (*a, z + 0.012), IRON)
                m.tri((*top[:2], z), (*a, z), (*b, z), IRON)
        m.tube(top, (*top[:2], top[2] + 0.07), 0.006, 0.006, IRON, n=3, cap=False)


def strung(m, a, b, count, sag):
    """A line from `a` to `b` with `count` lanterns on it, without their paper: the places of these."""
    a, b = np.asarray(a, float), np.asarray(b, float)

    def point(f):
        return a + (b - a) * f - np.array([0.0, 0.0, 4 * sag * f * (1 - f)])
    with m.part("iron", False):
        for k in range(24):
            m.tube(point(k / 24), point((k + 1) / 24), 0.009, 0.009, IRON, n=4, cap=False)
    tops = [tuple(point((k + 0.5) / count) - (0.0, 0.0, 0.07)) for k in range(count)]
    for top in tops:
        caps(m, top, 0.16)
    return tops


# ---------------------------------------------------------------------------------------------------- the two boats, the floor, the sail

def moored_hull(m, middle, way, size, look):
    """A workboat afloat, its bow along `way`: `size` (length, beam, depth, the bow's rise), `look` (strake, bottom, inside). Returns the place of a point of its own frame."""
    long, beam, depth, bow = size
    with m.part("wood", False):
        put = lofted_hull(m, (*middle, spec.WATER_Z), long, beam, depth, way, *look, bow=bow)
        _half, gunwale, keel = hull_section(1.0, beam, depth, bow)
        m.tube(put(0.47 * long, 0, -keel), put(0.5 * long + 0.04, 0, gunwale + 0.14), 0.07, 0.07, POST, n=6)      # the stem
    return put


def stage_floor(m):
    """The planks along the stage on three trestles that stand in the inner boat, and the crates the players sit on."""
    s0, s1, n0, n1, count = S["floor"]
    thick, wide = S["plank"], (n1 - n0) / count
    with m.part("wood", False):
        for k in range(count):
            m.box(on_stage(0.05 * ((k * 5) % 7 - 3) / 3 + 0.5 * (s0 + s1), n0 + (k + 0.5) * wide, DECK - 0.5 * thick), (s1 - s0, wide - 0.014, thick), ALONG, tone(PLANK, (1.12, 1.0, 1.18, 1.06, 0.96)[k % 5]))
        for s in (-1.9, 0.0, 1.9):
            m.box(on_stage(s, 0.5 * (n0 + n1), DECK - thick - 0.07), (0.14, n1 - n0 - 0.1, 0.14), ALONG, tone(POST, 0.85))
            for n in (-0.85, 0.75):
                for foot in (-0.2, 0.2):
                    m.tube(on_stage(s + foot, n, 0.28), on_stage(s, n, DECK - thick - 0.1), 0.05, 0.05, tone(POST, 0.8), n=5)
        for s, n, _turn, _plays in S["players"]:
            m.box(on_stage(s, n - 0.35, DECK + 0.21), (0.55, 0.42, 0.42), ALONG, tone(PLANK, 0.85))


def yard(look):
    """The throat and the peak of the yard (s, n, z) with the sail `look`: "up", "half" or "down"."""
    ends = [np.array(p) for p in S["yard"]]
    if look != "up":
        ends[0][2], ends[1][2] = S[look][:2]
    return ends


def sail_point(u, w, look="up"):
    """The point of the sail at `u` along the yard (0 the throat .. 1 the peak) and `w` down (0 the yard .. 1 the foot), on an evening without wind: full, or slack in folds across."""
    (throat, peak), (tack, clew) = yard(look), (np.array(p) for p in S["foot"])
    s, n, z = (1 - w) * (throat + (peak - throat) * u) + w * (tack + (clew - tack) * u)
    arch = math.sin(math.pi * u)
    n += S["belly"] * arch * (0.75 * math.sin(math.pi * w ** 0.8) + 0.30 * w)
    if look == "half":                                                               # slack: a few wide folds across, deeper toward the foot
        n += S["half"][2] * w ** 1.2 * math.sin(16 * w + 1.2 * math.sin(math.pi * u))
    else:                                                                            # folds that fall from the peak
        n += 0.10 * math.sin(17 * u + 5.5 * w * (1 - u) + 1) * w * (1 - 0.4 * w) + 0.05 * math.sin(38 * u - 7 * w) * w * w
    z -= 0.20 * arch * w ** 6
    s -= (u - 0.5) * 0.30 * math.sin(math.pi * w)
    return on_stage(s, n, z)


def sail_cells(look="up"):
    """The cells of the sail: (the middle's u, w; the four corners)."""
    cols, rows = SAIL_CELLS[look]
    points = [[sail_point(i / cols, j / rows, look) for i in range(cols + 1)] for j in range(rows + 1)]
    for j in range(rows):
        for i in range(cols):
            yield (i + 0.5) / cols, (j + 0.5) / rows, (points[j + 1][i], points[j + 1][i + 1], points[j][i + 1], points[j][i])


def shine(u, w):
    """How much of the lamps' light comes through the cloth at (u, w), 0 .. 1: brightest behind the singer (spec.STAGE pool), the mast's shadow over it."""
    pu, pw, wide, high, rim = S["pool"]
    light = rim + (1 - rim) * math.exp(-((u - pu) / wide) ** 2 - ((w - pw) / high) ** 2)
    su, narrow = S["shade"]
    return light * (1 - 0.55 * math.exp(-((u + 0.05 * (1 - w) - su) / narrow) ** 2))


def lit_sail():
    """The sail with the lamps behind it, in SAIL_STEPS tones, a light each."""
    steps = {}
    for u, w, corners in sail_cells():
        m = steps.setdefault(round(SAIL_STEPS * shine(u, w)), Mesh())
        with m.part("lit", False):
            m.quad(*corners, LANTERN, e=0.9)
    out = []
    for k, m in sorted(steps.items()):
        linear = np.clip(CLOTH * (k / SAIL_STEPS) ** DIM, 0, 1)
        out.append((tuple(float(c) for c in np.where(linear < 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)), True, m))
    return out


def rigging(m, look):
    """The yard of the outer boat with its lashings, the halyard, the ropes of the sail's lower corners, and the cloth of the sail where no lamp is behind it: slack under the half hoisted
    yard, or a bundle on the lowered one."""
    s, n, high, _r = S["mast"]
    throat, peak = yard(look)
    way = (peak - throat) / np.linalg.norm(peak - throat)
    off = np.array([0.0, -0.09, 0.06])
    with m.part("wood", False):
        m.tube(on_stage(*(throat - 0.5 * way + off)), on_stage(*(peak + 0.45 * way + off)), 0.095, 0.06, tone(POST, 0.9), n=8)
    with m.part("cloth", False):
        m.tube(on_stage(s, n, high - 0.1), on_stage(*(throat + (peak - throat) * 0.29)), 0.014, 0.014, HEMP, n=4, cap=False)
        for k in range(14):                                                          # the lashings round the yard
            p = throat + (peak - throat) * k / 13 + off
            m.tube(on_stage(*(p - 0.03 * way)), on_stage(*(p + 0.03 * way)), 0.115, 0.115, HEMP, n=6, cap=False)
        if look == "down":
            _z0, _z1, r, hang = S["down"]
            rings = []
            for i in range(41):
                p = throat + (peak - throat) * i / 40
                thick = r * (0.75 + 0.25 * abs(math.sin(14 * math.pi * i / 40 * 0.5))) * (0.55 if i in (0, 40) else 1.0)
                rings.append([on_stage(*(p + (0.0, thick * math.cos(q) + 0.05, -0.12 - hang * 0.5 + (0.5 * hang + 0.05) * math.sin(q) - 0.05 * math.sin(1.7 * i)))) for q in np.linspace(0, 2 * math.pi, 11)])
            for a, b in zip(rings, rings[1:]):
                for k in range(10):
                    m.quad(a[k], b[k], b[k + 1], a[k + 1], tone(CANVAS, 0.92 + 0.08 * (k % 2)))
            return
        for a, b in ((S["foot"][1], (4.4, -2.5, 1.1)), (S["foot"][0], (-3.9, -3.3, 1.6))):
            m.tube(on_stage(*a), on_stage(*b), 0.014, 0.014, HEMP, n=4, cap=False)
        if look == "half":
            for _u, _w, corners in sail_cells(look):
                m.quad(*corners, CANVAS)


def workboats(m):
    """The two boats with what stands on them, lashed together."""
    for s, n, long, beam, depth, bow, strake, bottom in S["boats"]:
        moored_hull(m, on_stage(s, n, 0)[:2], ALONG + math.pi, (long, beam, depth, bow), (strake, bottom, INSIDE))
    stage_floor(m)
    s, n, high, r = S["mast"]
    with m.part("wood", False):
        m.tube(on_stage(s, n, 0.2), on_stage(s, n, high), r, 0.6 * r, POST, n=10)
    with m.part("cloth", False):
        for b in ((-4.4, -3.35, 1.85), (4.4, -4.2, 1.1), (0.4, -4.75, 1.0)):         # the stays
            m.tube(on_stage(s, n, high - 0.12), on_stage(*b), 0.014, 0.014, HEMP, n=4, cap=False)
    s, n = S["tools"]
    with m.part("wood", False):                                                      # the box of tools, a hammer on its lid
        m.box(on_stage(s, n, DECK + 0.13), (0.52, 0.26, 0.26), ALONG + 0.3, (0.24, 0.36, 0.42))
        m.box(on_stage(s + 0.05, n, DECK + 0.28), (0.30, 0.035, 0.035), ALONG + 0.7, PLANK)


def rail_places():
    """The places of the lanterns along the inner boat, on the public's side."""
    s, n, long, beam, depth, bow = S["boats"][1][:6]
    s0, s1, count = S["rail"]
    out = []
    for k in range(count):
        u = s1 + (s0 - s1) * k / (count - 1)
        half, gunwale, _keel = hull_section(-u / (0.5 * long), beam, depth, bow)
        out.append(on_stage(s + u, n + half + 0.19, gunwale - 0.02))
    return out


def middle():
    """The middle of the two boats, which the surge turns them about."""
    return on_stage(0, 0.5 * S["boats"][0][1], 0)[:2]


# ---------------------------------------------------------------------------------------------------- the public in its boats

def public_place(k):
    """(the middle of the public's boat k, the way of its bow, its size)."""
    (x, y), stern, long, beam, depth, bow = PUBLIC["boats"][k][:6]
    way = math.radians(stern)
    return (x + 0.5 * long * math.cos(way), y + 0.5 * long * math.sin(way)), way + math.pi, (long, beam, depth, bow)


def seats():
    """The places in the public's boats: (boat, feet x, y, z, the way they look in radians from east): two on a thwart, facing the bow."""
    out = []
    for k in range(len(PUBLIC["boats"])):
        (x, y), way, (_long, _beam, depth, _bow) = public_place(k)
        ca, sa = math.cos(way), math.sin(way)
        for u in PUBLIC["thwarts"]:
            for v in (0.5 * PUBLIC["apart"], -0.5 * PUBLIC["apart"]):
                a = u + PUBLIC["feet"]
                out.append((k, x + a * ca - v * sa, y + a * sa + v * ca, FLOOR * depth, way))
    return out


def person(m, place, way, k, sits=False):
    """Somebody of the public as a still figure, seen from afar alone: feet, or with `sits` the hips, at `place`, looking along `way`; `k` draws the size, the cloth and the hair."""
    q = 0.92 + 0.02 * ((k * 7) % 8)
    cloth = tone(((0.30, 0.38, 0.52), (0.62, 0.34, 0.30), (0.82, 0.78, 0.70), (0.36, 0.46, 0.40), (0.55, 0.45, 0.62), (0.80, 0.60, 0.34), (0.26, 0.28, 0.34))[k * 5 % 7], 1.0)
    skin, hair = (0.86, 0.68, 0.55), ((0.13, 0.11, 0.11), (0.20, 0.14, 0.11), (0.44, 0.42, 0.40))[k * 3 % 7 % 3]
    x, y, z = place
    ahead = np.array([math.cos(way), math.sin(way)])
    lean = 0.05 * math.sin(2.4 * k)
    with m.part("cloth", False):
        if sits:
            m.box((x + 0.20 * ahead[0], y + 0.20 * ahead[1], z + 0.07), (0.46, 0.30, 0.15), way, cloth)
            m.box((x + 0.42 * ahead[0], y + 0.42 * ahead[1], z - 0.18), (0.13, 0.26, 0.36), way, tone(cloth, 0.8))
            hips = z
        else:
            m.cyl((x, y), 0.13 * q, 0.16 * q, z, z + 0.84 * q, tone(cloth, 0.8), n=6, cap=False)
            hips = z + 0.80 * q
        up = np.array([x - lean * ahead[1], y + lean * ahead[0], hips + 0.54 * q])
        m.tube((x, y, hips), tuple(up), 0.17 * q, 0.19 * q, cloth, n=6)
        for side in (1, -1):                                                         # the arms: hanging, or the hands before the body
            shoulder = up + (-side * 0.21 * ahead[1], side * 0.21 * ahead[0], -0.05)
            hand = shoulder + (*(ahead * (0.26 if (k + side) % 3 else 0.05)), -0.34)
            m.tube(tuple(shoulder), tuple(hand), 0.05, 0.04, cloth, n=4)
    head = up + (*(0.02 * ahead), 0.19 * q)
    with m.part("plaster", False):
        m.tube(tuple(head - (0, 0, 0.17)), tuple(head + (0, 0, 0.02)), 0.055, 0.095, skin, n=6)
        crown = head + (*(-0.03 * ahead), 0.0)
        for low, high, r0, r1 in ((-0.10, 0.0, 0.09, 0.12), (0.0, 0.08, 0.12, 0.105), (0.08, 0.14, 0.105, 0.04)):
            m.tube(tuple(crown + (0, 0, low)), tuple(crown + (0, 0, high)), r0, r1, hair, n=7, cap=high > 0.1)


def public_boat(m, k):
    """The public's boat k: the hull with its flat bottom boards, the thwarts and who sits on them, the lanterns on its rails and on its foredeck, which are the island's lights."""
    middle, way, size = public_place(k)
    strake, bottom, bright = PUBLIC["boats"][k][6:]
    long, beam, depth, bow = size
    put = moored_hull(m, middle, way, size, (strake, bottom, INSIDE))
    t = 0.66                                                                         # the board on the foredeck
    half, gunwale, _keel = hull_section(t, beam, depth, bow)
    with m.part("wood", False):
        m.box(put(0.5 * t * long, 0, gunwale - 0.06), (0.62, 1.5 * half, 0.04), way, tone(PLANK, 1.1))
        for u in PUBLIC["thwarts"]:
            wide = 1.72 * hull_section(2 * u / long, beam, depth, bow)[0]
            m.box(put(u, 0, FLOOR * depth + PUBLIC["high"] - 0.025), (PUBLIC["wide"], wide, 0.05), way, tone(PLANK, 1.05))
    tops = [put(0.5 * t * long, 0, gunwale + 0.34)]
    for t in PUBLIC["lanterns"]:
        half, gunwale, _keel = hull_section(t, beam, depth, bow)
        tops += [put(0.5 * t * long, side * (half + 0.18), gunwale - 0.02) for side in (1, -1)]
    for top in tops:
        caps(m, top, 0.15)
        lantern_paper(m, top, 0.15, bright)
    for j, (boat, x, y, z, w) in enumerate(seats()):
        if boat == k and j % 11 != 7:                                                # a place or two is empty
            back = PUBLIC["feet"]
            person(m, (x - back * math.cos(w), y - back * math.sin(w), z + PUBLIC["high"]), w + 0.25 * math.sin(3.1 * j), j, sits=True)


def crowd(m):
    """Who stands on the quay while she sings, as still figures: rows along the edge, open at the gangway."""
    rows, x0, x1, apart, (gap0, gap1) = S["crowd"]
    singer = on_stage(*S["singer"], 0)
    k = 0
    for j, row in enumerate(rows):
        for i in range(int((x1 - x0) / apart)):
            k += 1
            x = x0 + (i + 0.5 * j + 0.3 * math.sin(5.3 * k)) * apart
            if gap0 < x < gap1 or k % 6 == 4:
                continue
            y = quay_face(x) - 1.0 + row + 0.22 * math.sin(2.9 * k)
            person(m, (x, y, quay_top(x, y)), math.atan2(singer[1] - y, singer[0] - x) + 0.3 * math.sin(1.7 * k), k)


# ---------------------------------------------------------------------------------------------------- on the quay, and what a foot meets

def boarding():
    """The way onto the floor: (its end on the quay, its end on the floor, how wide)."""
    (s, n), inner, wide = S["gangway"]
    x, y, _z = on_stage(s, n, 0)
    return np.array([x, y, quay_top(x, y) + 0.01]), np.array(on_stage(inner, n, DECK)), wide


def ashore(m):
    """What does not float and stands however the sail does: the gangway, the mooring ropes, the posts on the quay."""
    a, b, wide = boarding()
    d = b - a
    slope = math.atan2(d[2], np.hypot(*d[:2]))
    with m.part("wood", False):
        for k in range(8):
            m.box(tuple(a + d * (k + 0.5) / 8 - (0, 0, 0.025)), (np.linalg.norm(d) / 8 - 0.012, wide, 0.05), ALONG, tone(PLANK, (0.95, 1.05)[k % 2]), tilt=(slope, 0.0))
        for x, y, high in S["posts"]:
            m.tube((x, y, quay_top(x, y) - 0.1), (x, y, spec.QUAY_Z + high), 0.06, 0.045, POST, n=8)
    for x, s, n in ((-13.5, 4.3, -3.35), (-0.5, 4.3, 0.9)):                           # to the bollards
        rope(m, [(x, quay_face(x) + 0.7, spec.QUAY_Z + 0.3), (x, quay_face(x) - 1.08, spec.QUAY_Z + 0.1), on_stage(s, n, 1.05)], 0.05)


def tops_of_the_posts():
    return [np.array([x, y, spec.QUAY_Z + high - 0.05]) for x, y, high in S["posts"]]


def lantern_line(m):
    """The line of lanterns between the two posts of the quay: their places."""
    a, b = tops_of_the_posts()
    return strung(m, a, b, *S["between"])


def to_the_peak(m):
    """The line of lanterns from the first post to the peak of the hoisted yard: their places."""
    return strung(m, tops_of_the_posts()[0], on_stage(*(yard("up")[1] + (0.2, -0.05, 0.1))), *S["line"])


def quay_benches(m):
    """The benches of the quay and the board that says who sings, and when (the words come with its picture)."""
    long, deep, high, thick, leg = S["bench"]
    with m.part("wood", False):
        for x, y, way in S["benches"]:
            z, a = quay_top(x, y), math.radians(way) + 0.5 * math.pi
            m.box((x, y, z + high - 0.5 * thick), (long, deep, thick), a, PLANK)
            for u in (-0.5 * long + leg, 0.5 * long - leg):
                m.box((x + u * math.cos(a), y + u * math.sin(a), z + 0.5 * (high - thick)), (0.05, 0.8 * deep, high - thick), a, tone(PLANK, 0.85))
            m.box((x, y, z + 0.17), (long - 2 * leg, 0.04, 0.05), a, tone(PLANK, 0.8))
        x, y, way = S["board"]
        z, w = quay_top(x, y), math.radians(way)
        for side in (-0.3, 0.3):
            foot = (x - side * math.sin(w), y + side * math.cos(w))
            m.tube((*foot, z), (foot[0] - 0.10 * math.cos(w), foot[1] - 0.10 * math.sin(w), z + 1.25), 0.022, 0.022, POST, n=5)
            m.tube((foot[0] - 0.40 * math.cos(w), foot[1] - 0.40 * math.sin(w), z), (foot[0] - 0.10 * math.cos(w), foot[1] - 0.10 * math.sin(w), z + 1.2), 0.018, 0.018, POST, n=5)
        m.box((x - 0.04 * math.cos(w), y - 0.04 * math.sin(w), z + 0.85), (0.03, 0.72, 0.62), w, (0.90, 0.85, 0.72), tilt=(0.08, 0.0))


def made_ready(m):
    """The work that goes on while the sail is half up: the cable to the lamps, and a ladder at the first post."""
    points = []
    for s, n in S["cable"]:
        x, y, _z = on_stage(s, n, 0)
        points.append((x, y, (DECK if s < S["gangway"][1] + 0.2 else quay_top(x, y) + 0.02) + 0.025))
    with m.part("iron", False):
        for a, b in zip(points, points[1:]):
            m.tube(a, b, 0.016, 0.016, IRON, n=4, cap=False)
    (x, y), high = S["ladder"]
    px, py, _high = S["posts"][0]
    foot, top = np.array([x, y, quay_top(x, y)]), np.array([px, py, quay_top(px, py) + high])
    side = np.array([-(py - y), px - x, 0.0])
    side *= 0.2 / np.linalg.norm(side)
    with m.part("wood", False):
        for sign in (1, -1):
            m.tube(tuple(foot + sign * side), tuple(top + sign * side), 0.024, 0.024, tone(PLANK, 0.9), n=5)
        for k in range(1, 10):
            p = foot + (top - foot) * k / 10
            m.tube(tuple(p + side), tuple(p - side), 0.016, 0.016, PLANK, n=4, cap=False)


def solids(m):
    """What a foot meets of it before the storm: the gangway, the floor, the crates, the benches, the posts, and the sail behind her, which also keeps the camera before it."""
    a, b, wide = boarding()
    side = np.array([*(0.5 * wide * N), 0.0])
    s0, s1, n0, n1, _count = S["floor"]
    with m.collider(), m.part("wood", True):
        m.quad(tuple(a - side), tuple(a + side), tuple(b + side), tuple(b - side), POST)
        m.box(on_stage(0.5 * (s0 + s1), 0.5 * (n0 + n1), DECK - 0.2), (s1 - s0, n1 - n0, 0.4), ALONG, POST)
        for s, n, _turn, _plays in S["players"]:
            m.box(on_stage(s, n - 0.35, DECK + 0.21), (0.55, 0.42, 0.42), ALONG, POST)
        for x, y, way in S["benches"]:
            m.box((x, y, quay_top(x, y) + 0.5 * S["bench"][2]), (S["bench"][0], S["bench"][1], S["bench"][2]), math.radians(way) + 0.5 * math.pi, POST)
        for x, y, high in S["posts"]:
            m.cyl((x, y), 0.07, 0.07, spec.QUAY_Z - 0.1, spec.QUAY_Z + high, POST, n=6)
        m.box(on_stage(0.1, n0 + 0.03, DECK + 1.7), (7.3, 0.06, 3.4), ALONG, POST)


def lights():
    """The lamps of the stage, as harbour.town_lamps gives a lamp: (x, y, z, range, intensity, flicker, the states it is dark in). They burn on the festival night alone, which makes them lights of the sail (src/scene/Lamps.h TownLamps)."""
    return [(*on_stage(s, n, z), reach, strength, 0.03, dark) for s, n, z, reach, strength, dark in S["lamps"]]


# ---------------------------------------------------------------------------------------------------- the storm night

def lost_hull(m, w, solid=False):
    """A boat of spec.STAGE_STORM where it lies; `solid`: its closed hull stops a body."""
    long, beam, depth, bow = w["size"]
    local = Mesh()
    with local.part("wood", False):
        put = lofted_hull(local, (0, 0, 0), long, beam, depth, 0.0, *w["look"], bow=bow)
        if "mast" in w:
            u, high, r = w["mast"]
            local.tube((u, 0, -0.2), (u, 0, high), r, 0.6 * r, POST, n=10)
    if solid:
        with local.collider(), local.part("wood", True):
            lofted_hull(local, (0, 0, 0), long, beam, depth, 0.0, *w["look"], bow=bow)
            t = np.linspace(-1.0, 1.0, 7)
            rims = [(0.5 * q * long, *hull_section(q, beam, depth, bow)[:2]) for q in t]
            for (u0, h0, g0), (u1, h1, g1) in zip(rims, rims[1:]):                   # the lid, gunwale to gunwale
                local.quad(put(u0, -h0, g0), put(u1, -h1, g1), put(u1, h1, g1), put(u0, h0, g0), POST)
    set_down(m, local, w)


def torn_sail(m):
    """The yard, hanging by its peak from the head of the mast into the water, with the rags of the sail on it."""
    w, y = STORM["sail"], STORM["yard"]
    u, high, _r = w["mast"]
    top = turned([(u, 0.0, high - 0.25)], w)[0]
    level = math.sqrt(y["long"] ** 2 - (top[2] - y["low"]) ** 2)
    way = math.radians(y["way"])
    out = np.array([math.cos(way), math.sin(way), 0.0])
    side = np.array([-out[1], out[0], 0.0])
    low = np.array([*(top + level * out)[:2], y["low"]])
    with m.part("wood", False):
        m.tube(tuple(top + (top - low) * 0.05), tuple(low), 0.06, 0.095, tone(POST, 0.9), n=8)

    def point(f, g, long, a, b):
        """On a rag from `a` to `b` of the yard: f along it, g down, `long` metres of cloth."""
        p = top + (low - top) * (a + (b - a) * f)
        fold = 0.10 * math.sin(72 * f * (b - a) + 3 * g) * (0.3 + g) + 0.25 * g * g
        fall = long * g * (0.82 + 0.18 * math.sin(9 * f + a * 40))
        spare = max(0.12 - (p[2] - fall), 0.0)                                       # what is too long floats
        return tuple(p + side * (fold + 0.75 * spare) + out * 0.1 * math.sin(6 * g + 9 * f) * g - (0, 0, fall - spare))
    with m.part("cloth", False):
        for a, b, long in y["rags"]:
            cols, rows = max(3, round(24 * (b - a))), 12
            for i in range(cols):
                for j in range(rows - (i * 5 % 3)):                                  # the hem is ragged
                    q = [point(p / cols, r / rows, long, a, b) for p, r in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))]
                    m.quad(*q, tone((0.62, 0.50, 0.32), (1.0, 0.92, 1.05)[i % 3]))


def driftwood(m):
    """A piece of the floor adrift on its bearers and the loose boards, on the water and on the quay."""
    x, y, turn, longs = STORM["raft"]
    t = math.radians(turn)
    wide = 0.24
    with m.part("wood", False):
        for a in (-0.6, 0.6):
            m.box((x + a * math.cos(t), y + a * math.sin(t), 0.03), (0.14, wide * len(longs), 0.14), t, tone(POST, 0.85))
        for k, long in enumerate(longs):
            b = wide * (k - 0.5 * (len(longs) - 1))
            m.box((x - b * math.sin(t), y + b * math.cos(t), 0.125), (long, wide - 0.015, S["plank"]), t, tone(PLANK, (0.95, 0.85, 1.0, 0.9)[k % 4]))
        for k, (bx, by, z, long, turn) in enumerate(STORM["boards"]):
            m.box((bx, by, z), (long, 0.2, S["plank"]), math.radians(turn), tone(PLANK, 0.8 + 0.05 * (3 * k % 5)))


def fallen_lantern(m, x, y, turn, press):
    """A paper lantern on its side, wet and pressed flat to the share `press` of its height."""
    rings = ((-0.18, 0.08), (-0.10, 0.145), (0.0, 0.16), (0.10, 0.145), (0.18, 0.08))
    z, t = quay_top(x, y), math.radians(turn)

    def point(a, r, k):
        q = 2.0 * math.pi * k / 10
        return x + a * math.cos(t) - r * math.cos(q) * math.sin(t), y + a * math.sin(t) + r * math.cos(q) * math.cos(t), z + press * (0.16 + r * math.sin(q))
    with m.part("cloth", False):
        for (a0, r0), (a1, r1) in zip(rings, rings[1:]):
            for k in range(10):
                m.quad(point(a0, r0, k), point(a1, r1, k), point(a1, r1, k + 1), point(a0, r0, k + 1), (0.90, 0.85, 0.73))


def broken(m):
    """What the storm night has left of the stage (spec.STAGE_STORM)."""
    lost_hull(m, STORM["sail"])
    torn_sail(m)
    lost_hull(m, STORM["sunk"])
    lost_hull(m, STORM["capsized"])
    lost_hull(m, STORM["thrown"], solid=True)
    driftwood(m)
    for lantern in STORM["lanterns"]:
        fallen_lantern(m, *lantern)
