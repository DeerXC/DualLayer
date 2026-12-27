"""The stage of the festival (docs/DESIGN.md 8.9; spec.STAGE): two workboats moored before the quay, the old lug sail of the outer one behind a floor of planks on the inner one, and the
public in boats of its own round it (spec.STAGE_PUBLIC).

The boats, the floor and the gangway stand in every state before the storm; the storm night has what is left of them, whatever was changed (spec.STAGE_STORM). The sail has three looks
(src/scene/SceneData.h Sail): half hoisted while the stage is made ready, up and lit with the public before it, lowered on its yard. What the lamps behind the sail light is kept apart as
(its colour, whether that colour is its own, its mesh): it has one share of light of its own (src/render/Models.h SetSailLight).

The stage's own frame: s along the two boats toward the quay, n toward the public, z over the water.
"""
import math
from pathlib import Path

import numpy as np

from .. import fleet, spec
from ..mesh import P, Mesh
from ..terrain import quay_face
from .blocks import tone
from .boats import FLOOR, Hull, SECTION, STATIONS, hull_section, lofted_hull, net_heap, planks_inside, planks_outside, raked, rope, round_pole
from .fair import fair_crate
from .wreck import set_down, turned

OPENING = Path(__file__).resolve().parents[4] / "data" / "opening.tsv"
S, PUBLIC, STORM = spec.STAGE, spec.STAGE_PUBLIC, spec.STAGE_STORM
TURN = math.radians(S["turn"])
N = np.array([math.cos(TURN), math.sin(TURN)])          # toward the public
D = np.array([-math.sin(TURN), math.cos(TURN)])         # along the boats, toward the quay
ALONG = TURN + 0.5 * math.pi                            # the way of D
DECK = S["deck"]
PLANK, POST = tone(P["wood"], 1.25), tone(P["wood"], 1.05)
INSIDE, HEMP, IRON, LANTERN = tone(P["wood"], 1.1), (0.62, 0.53, 0.38), (0.22, 0.23, 0.24), (1.0, 0.85, 0.5)
PAPER, CANVAS = (0.90, 0.85, 0.73), (0.80, 0.66, 0.44)
CLOTH = np.array([0.62, 0.39, 0.165])                   # linear: the ochre cloth with the lamp behind it
DIM = np.array([0.85, 1.05, 1.35])                      # how fast each channel leaves where the cloth is darker
SAIL_CELLS = dict(up=(4, 34), half=(14, 5))                                      # along each width of the cloth, down
SAIL_STEPS = 32                                         # tones of the light on the cloth, each a material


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

def planking(m, put, size, look):
    """The planks outside a hull, each lapped over the next one below, the rail along the gunwale and the rub under the strake: drawn on the closed hull of boats.lofted_hull, whose frame `put` gives."""
    c, (long, beam, depth, bow) = spec.STAGE_WOOD, size
    stations = []
    for i in range(STATIONS + 1):
        t = -1.0 + 2.0 * i / STATIONS
        half, gunwale, keel = hull_section(t, beam, depth, bow)
        stations.append([(raked(t, b) * long / 2, half * a, b * gunwale if b > 0 else b * keel) for a, b in SECTION])

    def edge(i, band, f, off, side):                                                 # the point at the part f of a band of the section, `off` m outside it
        (u0, v0, w0), (u1, v1, w1) = stations[i][band], stations[i][band + 1]
        return put(u0 + (u1 - u0) * f, side * (v0 + (v1 - v0) * f + off), w0 + (w1 - w0) * f)
    for band, count in enumerate(c["planks"]):
        for k in range(count):
            col = tone(look[band], (1.03, 0.92)[k % 2])
            for i in range(STATIONS):
                for side in (1, -1):
                    top = [edge(j, band, k / count, 0.004, side) for j in (i, i + 1)]
                    low = [edge(j, band, (k + 1) / count, c["lap"], side) for j in (i, i + 1)]
                    lip = [edge(j, band, (k + 1) / count, 0.0, side) for j in (i, i + 1)]
                    for (a, b), (d, e), dark in ((top, low, False), (low, lip, True)):
                        m.quad(*((b, a, d, e) if side < 0 else (a, b, e, d))[::-1], tone(look[band], 0.55) if dark else col)
    for side in (1, -1):
        for i in range(STATIONS):
            m.tube(edge(i, 0, 0.0, 0.0, side), edge(i + 1, 0, 0.0, 0.0, side), c["rail"], c["rail"], PLANK, n=6)
            m.tube(edge(i, 1, 0.0, 0.01, side), edge(i + 1, 1, 0.0, 0.01, side), c["rub"], c["rub"], POST, n=5)


def tyre(m, middle, across):
    """An old tyre that hangs flat at a boat's side; `across`: the way out from the hull, in plan."""
    r, thick = spec.STAGE_WOOD["tyre"]
    along = np.array([-across[1], across[0], 0.0])
    ring = [np.asarray(middle) + r * (math.cos(q) * along + math.sin(q) * np.array([0.0, 0.0, 1.0])) for q in np.linspace(0, 2 * math.pi, 15)]
    with m.part("iron", False):
        for a, b in zip(ring, ring[1:]):
            m.tube(tuple(a), tuple(b), thick, thick, IRON, n=7, cap=False)
        m.tube(tuple(ring[3]), tuple(ring[3] + (0.0, 0.0, 0.42)), 0.012, 0.012, HEMP, n=4, cap=False)


def moored_hull(m, middle, way, size, look):
    """A workboat afloat, its bow along `way`: `size` (length, beam, depth, the bow's rise), `look` (strake, bottom, inside). Returns the place of a point of its own frame."""
    long, beam, depth, bow = size
    with m.part("wood", False):
        put = lofted_hull(m, (*middle, spec.WATER_Z), long, beam, depth, way, *look, bow=bow)
        _half, gunwale, keel = hull_section(1.0, beam, depth, bow)
        planking(m, put, size, look)
        foot, water, head = put(0.44 * long, 0, -keel), put(0.485 * long, 0, -0.05), put(0.5 * long + 0.05, 0, gunwale + 0.2)      # the stem, from under the water in two pieces
        m.tube(foot, water, 0.085, 0.085, POST, n=8)
        m.tube(water, head, 0.085, 0.07, POST, n=8)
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
    """The point of the sail at `u` along the yard (0 the throat .. 1 the peak) and `w` down (0 the yard .. 1 the foot), on an evening without wind: full, or slack in upright folds."""
    (throat, peak), (tack, clew) = yard(look), (np.array(p) for p in S["foot"])
    s, n, z = (1 - w) * (throat + (peak - throat) * u) + w * (tack + (clew - tack) * u)
    arch = math.sin(math.pi * u)
    if look == "half":                                                               # slack: it hangs straight down from the yard in upright folds
        return on_stage(s, n + 0.25 * arch + S["half"][2] * math.sin(2 * math.pi * 11 * u + 1.5 * math.sin(7 * u)), z)
    n += S["belly"] * arch * (0.75 * math.sin(math.pi * w ** 0.8) + 0.30 * w)
    n += 0.10 * math.sin(17 * u + 5.5 * w * (1 - u) + 1) * w * (1 - 0.4 * w) + 0.05 * math.sin(38 * u - 7 * w) * w * w      # folds that fall from the peak
    z -= 0.20 * arch * w ** 6
    s -= (u - 0.5) * 0.30 * math.sin(math.pi * w)
    return on_stage(s, n, z)


def sail_cells(look="up"):
    """The cells of the sail: (the middle's u, w; the four corners)."""
    c, (cols, rows) = spec.SAIL_CLOTH, SAIL_CELLS[look]
    seams = np.arange(1, c["cloths"]) / c["cloths"]                                  # (a seam and a band have cells of their own: their edges are straight)
    us = np.unique(np.round(np.concatenate([np.linspace(0, 1, c["cloths"] * cols + 1), seams - 0.5 * c["seam"], seams + 0.5 * c["seam"]]), 5))
    us = us[~np.isin(us, np.round(seams, 5))]
    bands = np.array([[w - 0.5 * c["reef"], w + 0.5 * c["reef"]] for w in c["reefs"]]).ravel() if look == "up" else np.zeros(0)
    ws = np.unique(np.round(np.concatenate([np.linspace(0, 1, rows + 1), bands]), 5))
    points = [[sail_point(u, w, look) for u in us] for w in ws]
    for j in range(len(ws) - 1):
        for i in range(len(us) - 1):
            yield 0.5 * (us[i] + us[i + 1]), 0.5 * (ws[j] + ws[j + 1]), (points[j + 1][i], points[j + 1][i + 1], points[j][i + 1], points[j][i])


def weave(u, w, look="up"):
    """What the cloth itself lets through at (u, w), about 1: its widths differ, a seam, a band and a patch are two layers (spec.SAIL_CLOTH). In the slack folds of the half sail only the widths and the seams tell."""
    c = spec.SAIL_CLOTH
    k = int(u * c["cloths"])
    share = 1.0 + c["differ"] * (((k * 7) % c["cloths"]) / (c["cloths"] - 1) - 0.5)
    at = u * c["cloths"]
    seam, band, patch = c["through"]
    if 0 < round(at) < c["cloths"] and abs(at - round(at)) < 0.5 * c["seam"] * c["cloths"]:
        share *= seam
    if look != "up":
        return share
    if any(abs(w - q) < 0.5 * c["reef"] for q in c["reefs"]):
        share *= band
    if any(abs(u - pu) < du and abs(w - pw) < dw for pu, pw, du, dw in c["patches"]):
        share *= patch
    return share


def shine(u, w):
    """How much of the lamps' light comes through the cloth at (u, w), 0 .. 1: brightest behind the singer (spec.STAGE pool), the mast's shadow over it."""
    pu, pw, wide, high, rim = S["pool"]
    light = rim + (1 - rim) * math.exp(-((u - pu) / wide) ** 2 - ((w - pw) / high) ** 2)
    su, narrow = S["shade"]
    return light * (1 - 0.55 * math.exp(-((u + 0.05 * (1 - w) - su) / narrow) ** 2))


def lit_place():
    """The bright place of the hoisted sail, which the water mirrors: its middle, the middle of its side and of its top (x, y, z)."""
    pu, pw, wide, high, _rim = S["pool"]
    low, top = 1.0, max(pw - high, 0.0)
    middle = sail_point(pu, 0.5 * (low + top))
    side = sail_point(pu + 0.75 * wide, 0.5 * (low + top))
    return [middle, side, sail_point(pu, top)]


def lit_sail():
    """The sail with the lamps behind it, in SAIL_STEPS tones, a light each."""
    steps = {}
    for u, w, corners in sail_cells():
        m = steps.setdefault(min(SAIL_STEPS, round(SAIL_STEPS * shine(u, w) * weave(u, w))), Mesh())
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
            for u, w, corners in sail_cells(look):
                m.quad(*corners, tone(CANVAS, 0.12 * round(weave(u, w, look) / 0.12)))


def workboats(m):
    """The two boats with what stands on them, lashed together."""
    for s, n, long, beam, depth, bow, strake, bottom in S["boats"]:
        moored_hull(m, on_stage(s, n, 0)[:2], ALONG + math.pi, (long, beam, depth, bow), (strake, bottom, INSIDE))
    stage_floor(m)
    s, n, long, beam, depth, bow = S["boats"][1][:6]
    for u in spec.STAGE_WOOD["tyres"]:
        half, gunwale, _keel = hull_section(-u / (0.5 * long), beam, depth, bow)
        tyre(m, on_stage(s + u, n + half + 0.09, 0.42 * gunwale), N)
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


def public_seats():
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
    """Somebody of the public as a still figure, seen from afar alone: feet, or with `sits` the hips, at `place`, looking along `way`; `k` draws the size, the cloth, the hair and what
    they do: the hands in the lap, a clap, the arms on the knees, a word to the one beside. The outline is what is read: a body broader than deep, a neck, a head before its hair."""
    q = 0.92 + 0.02 * ((k * 7) % 8)
    cloth = tone(((0.30, 0.38, 0.52), (0.62, 0.34, 0.30), (0.82, 0.78, 0.70), (0.36, 0.46, 0.40), (0.55, 0.45, 0.62), (0.80, 0.60, 0.34), (0.26, 0.28, 0.34))[k * 5 % 7], 0.72)
    skin, hair = (0.86, 0.68, 0.55), ((0.13, 0.11, 0.11), (0.20, 0.14, 0.11), (0.44, 0.42, 0.40))[k * 3 % 7 % 3]
    woman = k * 5 % 7 in (1, 4, 6)
    legs = ((0.26, 0.28, 0.34), (0.40, 0.36, 0.30), (0.20, 0.24, 0.33))[k % 3]
    does = (k * 3 + k // 4) % 4                                                       # 0 the hands in the lap, 1 a clap, 2 the arms on the knees, 3 a word to the side
    lean, tip = (0.10, 0.06, 0.42 if sits else 0.05, 0.10)[does], (0.03, -0.03, 0.0, 0.16)[does]     # metres ahead and aside for each metre up the back
    look = (0.0, 0.0, 0.0, 0.75)[does]                                                # the turn of the head, to the side it leans to
    x, y, z = place
    ahead, side = np.array([math.cos(way), math.sin(way), 0.0]), np.array([-math.sin(way), math.cos(way), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    hips = np.array([x, y, z + (0.075 if sits else 0.86 * q)])

    def at(a, s, h):                                                                 # over the hips, bent as the back is
        return hips + (a + lean * max(h, 0.0)) * ahead + (s + tip * max(h, 0.0)) * side + h * up

    def rings(rows, col, n, fore=ahead, wide=side):                                  # rows of (the middle, half as wide, half as deep), closed by a point where both are 0
        loops = [[c + hw * math.cos(2 * math.pi * i / n) * wide + hd * math.sin(2 * math.pi * i / n) * fore for i in range(n)] for c, hw, hd in rows]
        for low, high, (_c, hw, _d), (_e, hw1, _f) in zip(loops, loops[1:], rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                a, b, c, d = (tuple(p) for p in (low[j], low[i], high[i], high[j]))
                if hw > 0.0:
                    m.tri(b, a, d if hw1 > 0.0 else c, col)
                if hw1 > 0.0:
                    m.tri(b, d, c, col)

    def limb(points, radii, col, n=7):
        for a, b, r0, r1 in zip(points, points[1:], radii, radii[1:]):
            m.tube(tuple(a), tuple(b), r0, r1, col, n=n, cap=False)

    broad = (0.175 if woman else 0.20) * q
    with m.part("cloth", False):
        for b in (1, -1):
            hip = hips + 0.085 * b * side
            apart = 0.02 if woman else 0.07
            knee = hip + (0.42 * q * ahead + apart * b * side + 0.015 * up if sits else 0.03 * ahead - 0.42 * q * up)
            heel = knee + ((0.05 + 0.05 * ((k + b) % 3)) * ahead - 0.42 * up if sits else -0.03 * ahead - 0.41 * q * up)
            limb((hip, 0.5 * (hip + knee), knee, 0.6 * knee + 0.4 * heel, heel), (0.095, 0.088, 0.066, 0.062, 0.042), legs)
            limb((heel - 0.02 * ahead, heel + 0.17 * ahead - 0.015 * up), (0.045, 0.012), (0.17, 0.14, 0.13), n=6)
        rows = ((-0.10, 0.155, 0.125), (0.0, 0.178, 0.135), (0.10, 0.158, 0.118), (0.20, 0.142 if woman else 0.158, 0.105), (0.33, broad - 0.018, 0.118), (0.43, broad, 0.112), (0.485, broad - 0.035, 0.092),
                (0.525, 0.085, 0.07), (0.55, 0.052, 0.052))
        rings([(at(0.012 * math.sin(6.0 * h), 0.0, h * q), hw * (q if h < 0.3 else 1.0), hd * q) for h, hw, hd in rows], cloth, 10)
        hands = []
        for b in (1, -1):                                                            # the arms
            shoulder = at(0.0, (broad - 0.035) * b, 0.455 * q)
            if not sits and (does == 0 or does == 3 and b < 0):                      # hanging
                elbow = shoulder + 0.045 * b * side - 0.255 * q * up - 0.01 * ahead
                hand = elbow - 0.225 * q * up + 0.05 * ahead
            else:
                elbow = shoulder + 0.055 * b * side + (-0.24 * up + 0.06 * ahead if does != 2 or not sits else -0.20 * up + 0.16 * ahead)
                to = {0: at(0.23, 0.035 * b, 0.09), 1: at(0.27, 0.03 * b, 0.33), 2: hips + 0.40 * ahead + 0.045 * b * side + 0.13 * up, 3: at(0.24, 0.12 * b, 0.12 if b < 0 else 0.30)}[does]
                hand = elbow + (to - elbow) * min(1.0, 0.25 * q / np.linalg.norm(to - elbow))
            limb((shoulder + 0.055 * up - 0.03 * b * side, shoulder + 0.02 * up, 0.5 * (shoulder + elbow), elbow, hand), (0.01, 0.058, 0.052, 0.046, 0.036), cloth, n=6)
            hands.append((hand, (hand - elbow) / np.linalg.norm(hand - elbow)))
    turn = look * (1.0 if tip >= 0.0 else -1.0)
    face, ear = math.cos(turn) * ahead + math.sin(turn) * side, -math.sin(turn) * ahead + math.cos(turn) * side
    neck = at(0.0, 0.0, 0.53 * q)
    skull = neck + 0.075 * up + (0.02 + 0.05 * lean) * ahead
    with m.part("plaster", False):
        for hand, on in hands:
            limb((hand - 0.01 * on, hand + 0.05 * on, hand + 0.115 * on), (0.03, 0.036, 0.014), skin, n=5)
        limb((neck - 0.02 * up, skull + 0.03 * up), (0.05, 0.045), skin, n=8)
        rings([(skull + a * face + h * up, hw, hd) for a, h, hw, hd in ((0.035, -0.035, 0.022, 0.022), (0.025, -0.01, 0.052, 0.055), (0.015, 0.04, 0.071, 0.078), (0.01, 0.10, 0.076, 0.086), (0.0, 0.16, 0.070, 0.080), (0.0, 0.20, 0.0, 0.0))], skin, 10, face, ear)
        # the hair: behind the face and over the forehead; short to the nape, to the shoulders, or tied in a knot
        nape = ((-0.055, -0.13, 0.055, 0.03), (-0.045, -0.04, 0.085, 0.055)) if woman and k % 2 else ((-0.04, -0.02, 0.05, 0.04),)
        rings([(skull + a * face + h * up, hw, hd) for a, h, hw, hd in (*nape, (-0.03, 0.05, 0.088, 0.075), (-0.02, 0.11, 0.092, 0.088), (-0.008, 0.155, 0.088, 0.098), (-0.008, 0.20, 0.066, 0.076), (-0.01, 0.228, 0.0, 0.0))], hair, 10, face, ear)
        if woman and not k % 2:
            knot = skull - 0.115 * face + 0.10 * up
            rings([(knot + h * up, r, r) for h, r in ((-0.045, 0.0), (-0.025, 0.036), (0.01, 0.046), (0.04, 0.03), (0.052, 0.0))], hair, 7)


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
    models = in_the_opening("afloat")
    for j, (boat, x, y, z, w) in enumerate(public_seats()):
        hips = (x - PUBLIC["feet"] * math.cos(w), y - PUBLIC["feet"] * math.sin(w))
        if boat == k and j % 11 != 7 and all(math.dist(hips, other) > 0.3 for other in models):       # a place or two is empty, and some are for models that move
            person(m, (*hips, z + PUBLIC["high"]), w + 0.12 * math.sin(3.1 * j), j, sits=True)


def in_the_opening(group):
    """Where the people of a group of data/opening.tsv are (x, y), models that move: the `audience` that stands on the quay, those `afloat` in the public's boats."""
    rows = (line.split("\t") for line in OPENING.read_text(encoding="utf-8").splitlines() if line.startswith("figure\t"))
    feet = [row[2].split() for row in rows if row[4:5] == [group]]
    return [(float(x), float(y)) for x, _high, y in feet]


def crowd(m):
    """Who stands on the quay while she sings, as still figures: rows along the edge, open at the gangway, and none within `clear` m of one of the `audience`."""
    rows, x0, x1, apart, (gap0, gap1), clear = S["crowd"]
    singer, people = on_stage(*S["singer"], 0), in_the_opening("audience")
    k = 0
    for j, row in enumerate(rows):
        for i in range(int((x1 - x0) / apart)):
            k += 1
            x = x0 + (i + 0.5 * j + 0.3 * math.sin(5.3 * k)) * apart
            if gap0 < x < gap1 or k % 6 == 4:
                continue
            y = quay_face(x) - 1.0 + row + 0.22 * math.sin(2.9 * k)
            if any(math.dist((x, y), feet) < clear for feet in people):
                continue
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
    """A boat of spec.STAGE_STORM where it lies, built as the fishing boats are (boats.py); `solid`: its closed hull stops a body."""
    long, beam, depth, bow = w["size"]
    strake, bottom, inner = w["look"]
    thick, local = fleet.LOST["timber"], Mesh()
    kind = dict(fleet.YARD, thwarts=fleet.LOST["thwarts"], **{k: thick * fleet.YARD[k] for k in ("lap", "rail", "rail_thick", "rub", "stem", "stem_out", "head")})
    seams, cut = fleet.YARD["seams"], fleet.LOST["split"]
    kind["seams"] = (seams[0], *(tuple(a + (b - a) * e / cut for a, b in zip(p, q)) for p, q in zip(seams[1:], seams[2:]) for e in range(cut)), seams[-1])
    kind.update({k: 1 + cut * (kind[k] - 1) for k in ("dry", "boot")})
    h = Hull(0.0, 0.0, 0.0, kind, dict(length=long, beam=beam, depth=depth, bow=bow))
    look = dict(fleet.BASE, sheer=strake, hull=bottom, boot=tone(bottom, 0.8), inside=inner, seed=int(10 * long), gone=(0, 0, 0, 0))      # whole, and seen from below too
    with local.part("wood", False):
        planks_outside(local, h, look)
        planks_inside(local, h, look)
        if "mast" in w:
            u, high, r = w["mast"]
            floor = FLOOR * depth
            local.box((u, 0.0, floor + 0.09), (0.9, 0.5, 0.18), 0.0, tone(POST, 0.85))                   # the step it stands in
            round_pole(local, h, (u, 0, floor), (u, 0, high), r, 0.6 * r, POST, n=10)
    if solid:
        with local.collider(), local.part("wood", True):
            put = lofted_hull(local, (0, 0, 0), long, beam, depth, 0.0, *w["look"], bow=bow)
            t = np.linspace(-1.0, 1.0, 7)
            rims = [(0.5 * q * long, *hull_section(q, beam, depth, bow)[:2]) for q in t]
            for (u0, h0, g0), (u1, h1, g1) in zip(rims, rims[1:]):                   # the lid, gunwale to gunwale
                local.quad(put(u0, -h0, g0), put(u1, -h1, g1), put(u1, h1, g1), put(u0, h0, g0), POST)
    set_down(m, local, w)


def lost_hulls(m):
    """The four boats of the storm night, drawn as the fishing boats are."""
    for name in ("sail", "sunk", "capsized", "thrown"):
        lost_hull(m, STORM[name], solid=name == "thrown")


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


def washed_crates(m):
    """The crates of the fair that the wave left under the bow of the thrown boat; solid."""
    rng = np.random.default_rng(5)
    for x, y, turn, size, kind in STORM["crates"]:
        t = math.radians(turn)
        place = lambda u, v, x=x, y=y, t=t: (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t))
        foot = quay_top(x, y)
        fair_crate(m, (place, t, foot), size, kind, tone(PLANK, 0.8), None, (True,) * 4, True, rng)
        with m.collider():
            m.box((x, y, foot + 0.5 * size[2]), size, t, PLANK)


def spilled_nets(m):
    """The nets of the thrown boat, wet, heaped along the line on which it lies."""
    for x, y, turn, size, seed in STORM["nets"]:
        local, h = Mesh(), Hull(0.0, 0.0, 0.0, fleet.YARD, dict(length=5.0, beam=1.8, depth=0.9, bow=0.34))
        with local.part("wood", False):
            net_heap(local, h, fleet.BASE, (0.0, 0.0), size, seed)
        set_down(m, local, dict(at=(x, y, quay_top(x, y) - FLOOR * h.b["depth"] - 0.04), heading=turn, heel=0.0, trim=0.0))


def driftwood(m):
    """A piece of the floor adrift on its bearers and the loose boards, on the water and on the quay."""
    x, y, sea, turn, longs = STORM["raft"]
    t = math.radians(turn)
    wide = 0.24
    with m.part("wood", False):
        for a in (-0.6, 0.6):
            m.box((x + a * math.cos(t), y + a * math.sin(t), sea + 0.03), (0.14, wide * len(longs), 0.14), t, tone(POST, 0.85))
        for k, long in enumerate(longs):
            b = wide * (k - 0.5 * (len(longs) - 1))
            m.box((x - b * math.sin(t), y + b * math.cos(t), sea + 0.125), (long, wide - 0.015, S["plank"]), t, tone(PLANK, (0.95, 0.85, 1.0, 0.9)[k % 4]))
        for k, (bx, by, z, long, turn) in enumerate(STORM["boards"]):
            m.box((bx, by, z), (long, 0.2, S["plank"]), math.radians(turn), tone(PLANK, 0.8 + 0.05 * (3 * k % 5)))


def fallen_lantern(m, x, y, turn, press):
    """A paper lantern on its side, wet and pressed flat to the share `press` of its height: the paper drawn in between its hoops, a dent
    where it struck, a cap at each end and the cord that tore."""
    hoops, around, long, r = 9, 24, 0.20, 0.16
    z, t = quay_top(x, y), math.radians(turn)
    wet, hoop = (0.72, 0.60, 0.40), (0.40, 0.31, 0.20)

    def place(a, across, up):
        return x + a * math.cos(t) - across * math.sin(t), y + a * math.sin(t) + across * math.cos(t), z + up

    def point(a, share, k):
        q = 2.0 * math.pi * k / around
        dent = 1.0 - 0.32 * math.exp(-((a - 0.06) / 0.07) ** 2 - ((math.remainder(q - 1.9, 2.0 * math.pi)) / 0.6) ** 2)
        s = share * r * dent
        return place(a, s * math.cos(q) * (1.0 + 0.35 * (1.0 - press)), press * (r + s * math.sin(q)))
    rings = []                                                          # (along, share of the radius, its colour up to the next)
    for k in range(hoops):
        a = long * (2.0 * k / (hoops - 1) - 1.0)
        full = math.sqrt(1.0 - 0.78 * (a / long) ** 2)
        rings.append((a - 0.003, full, hoop))
        rings.append((a + 0.003, full, wet))
        if k + 1 < hoops:
            b = a + long / (hoops - 1)
            rings.append((b, 0.955 * math.sqrt(1.0 - 0.78 * (b / long) ** 2), wet))
    with m.part("cloth", False):
        for (a0, r0, col), (a1, r1, _next) in zip(rings, rings[1:]):
            for k in range(around):
                m.quad(point(a0, r0, k), point(a1, r1, k), point(a1, r1, k + 1), point(a0, r0, k + 1), col)
    with m.part("iron", False):
        for a, out in ((-long - 0.003, -0.022), (long + 0.003, 0.022)):
            for k in range(around):
                p, q = point(a, 0.50, k), point(a, 0.50, k + 1)
                p1, q1 = point(a + out, 0.50, k), point(a + out, 0.50, k + 1)
                m.quad(*((p, p1, q1, q) if out > 0 else (q, q1, p1, p)), IRON)
                m.tri(*((place(a + out, 0.0, press * r), p1, q1)[::1 if out > 0 else -1]), IRON)
        cord = [place(long + 0.022, 0.0, press * r), place(long + 0.07, 0.03, 0.05), place(long + 0.13, 0.02, 0.008), place(long + 0.20, -0.05, 0.008), place(long + 0.27, -0.03, 0.008)]
        for p, q in zip(cord, cord[1:]):
            m.tube(p, q, 0.005, 0.005, HEMP, n=5, cap=False)


def broken(m):
    """What the storm night has left of the stage (spec.STAGE_STORM) beside its hulls."""
    torn_sail(m)
    driftwood(m)
    washed_crates(m)
    spilled_nets(m)
    for lantern in STORM["lanterns"]:
        fallen_lantern(m, *lantern)
