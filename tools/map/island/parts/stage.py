"""The stage of the festival (docs/DESIGN.md 8.9; spec.STAGE): two workboats moored before the quay, the old lug sail of the outer one behind a floor of planks on the inner one, and the
public in boats of its own round it (spec.STAGE_PUBLIC).

The boats, the floor and the gangway stand in every state before the storm; the storm night has what is left of them, whatever was changed (spec.STAGE_STORM). The sail has three looks
(src/scene/SceneData.h Sail): half hoisted while the stage is made ready, up and lit with the public before it, lowered on its yard. What the lamps behind the sail light is kept apart as
(its colour, whether that colour is its own, its mesh): it has one share of light of its own (src/render/Models.h SetSailLight).

The stage's own frame: s along the two boats toward the quay, n toward the public, z over the water.
"""
import functools
import math
import types

import numpy as np
from shapely.geometry import MultiPoint

from .. import fleet, spec
from .. import mesh as M
from ..mesh import P, Mesh, below
from ..terrain import quay_face
from .blocks import tone
from .boats import FLOOR, Hull, deck_mat, hull_section, hung_tyre, lofted_hull, oar, planks_inside, planks_outside, rope, rope_posts, round_pole, rudder, stow, thwart, timber
from .fair import fair_crate
from . import goods as G
from .goods import heaped_net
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

def swings(m, top):
    """What is made inside the block swings about the end of the cord of the lantern whose upper cap is at `top`: its paper and its caps, made apart, as one."""
    cord = (*top[:2], top[2] + 0.07)
    return m.hung(M.LANTERN, None, below(cord), own=cord)


def lantern_paper(m, top, r, lit=True):
    """The paper of a lantern of the radius `r` that hangs with its upper cap at `top`, a barrel: `lit`, or plain paper."""
    rings = ((0.0, 0.5), (0.2, 0.9), (0.5, 1.0), (0.8, 0.9), (1.0, 0.5))
    with m.part("lit" if lit else "cloth", False), swings(m, top):
        for (h0, r0), (h1, r1) in zip(rings, rings[1:]):
            m.cyl(top[:2], r * r0, r * r1, top[2] - 2.5 * r * (1 - h0), top[2] - 2.5 * r * (1 - h1), LANTERN if lit else PAPER, n=10, cap=False, e=0.9 if lit else 0.0)


def caps(m, top, r):
    """The two black caps of a lantern and the cord it hangs by."""
    with m.part("iron", False), swings(m, top):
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

def big_hull(x, y, way, size, thwarts, head=1.0):
    """The hull of a boat larger than the fishing boats (boats.Hull): `size` its length, beam, depth and the bow's rise; the timbers thicker, the stem as she is long, the strakes under the sheer split
    (fleet.LOST); `head`: how high the stem stands over the rail, a part of a fishing boat's."""
    big = fleet.LOST
    kind = dict(fleet.YARD, thwarts=thwarts, **{k: big["timber"] * fleet.YARD[k] for k in ("lap", "rail", "rail_thick", "rub")}, head=head * fleet.YARD["head"],
                **{k: size[0] / spec.BOAT["length"] * fleet.YARD[k] for k in ("stem", "stem_out")})
    seams, cut = fleet.YARD["seams"], big["split"]
    kind["seams"] = (seams[0], *(tuple(a + (b - a) * e / cut for a, b in zip(p, q)) for p, q in zip(seams[1:], seams[2:]) for e in range(cut)), seams[-1])
    kind.update({k: 1 + cut * (kind[k] - 1) for k in ("dry", "boot")})
    return Hull(x, y, way, kind, dict(zip(("length", "beam", "depth", "bow"), size)))


def workboat(m, h, strake, bottom, seed):
    """A boat of the stage or of its public afloat: its planks, posts and rudder. Returns its look."""
    look = dict(fleet.BASE, sheer=strake, hull=bottom, boot=tone(bottom, 0.8), inside=INSIDE, bench=tone(fleet.BASE["bench"], 0.8), seed=seed)
    with m.part("wood", False):
        planks_outside(m, h, look)
        planks_inside(m, h, look)
        rope_posts(m, h, look)
        rudder(m, h, look)
    return look


def riser(m, h, look, w, along=(-0.9, 0.5)):
    """The timber along the ribs on each side, its top at the height w, that carries the ends of the thwarts."""
    t = np.linspace(*along, 9 if along[1] - along[0] > 0.5 else 2)
    for s in (1, -1):
        line = [h.within(q, w - 0.09, s, 0.05) for q in t]
        for a, b in zip(line, line[1:]):
            timber(m, h, a, b, 0.06, 0.09, look["rail"])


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


def sail_grid(look):
    """The lines between the cells of the sail: the shares along the yard and down."""
    c, (cols, rows) = spec.SAIL_CLOTH, SAIL_CELLS[look]
    seams = np.arange(1, c["cloths"]) / c["cloths"]                                  # (a seam and a band have cells of their own: their edges are straight)
    us = np.unique(np.round(np.concatenate([np.linspace(0, 1, c["cloths"] * cols + 1), seams - 0.5 * c["seam"], seams + 0.5 * c["seam"]]), 5))
    us = us[~np.isin(us, np.round(seams, 5))]
    bands = np.array([[w - 0.5 * c["reef"], w + 0.5 * c["reef"]] for w in c["reefs"]]).ravel() if look == "up" else np.zeros(0)
    ws = np.unique(np.round(np.concatenate([np.linspace(0, 1, rows + 1), bands]), 5))
    return us, ws


def sail_cells(look="up"):
    """The cells of the sail: (the middle's u, w; the four corners)."""
    us, ws = sail_grid(look)
    points = [[sail_point(u, w, look) for u in us] for w in ws]
    for j in range(len(ws) - 1):
        for i in range(len(us) - 1):
            yield 0.5 * (us[i] + us[i + 1]), 0.5 * (ws[j] + ws[j + 1]), (points[j + 1][i], points[j + 1][i + 1], points[j][i + 1], points[j][i])


def in_the_wind(look):
    """The block (of a mesh) inside which what is made of the sail `look` moves in the wind (spec.SAIL_CLOTH free): the slack cloth between its yard and its two tied corners with the free edge behind, the full one only at its free edges, the way from
    the peak down to the clew and the foot."""
    f = spec.SAIL_CLOTH["free"]
    points = {}
    us, ws = sail_grid(look)
    for w in ws:
        for u in us:
            leech = f["leech"] * math.sin(math.pi * w) * u ** f["within"]                 # (the edge from the peak to the clew is held at its two ends alone)
            points[sail_point(u, w, look)] = leech + (f["slack"] * math.sin(math.pi * u) * math.sin(0.5 * math.pi * w) if look == "half" else f["foot"] * math.sin(math.pi * u) * w ** f["within"])
    return lambda m: m.hung(M.SAIL, np.subtract(on_stage(0, 1, 0), on_stage(0, 0, 0)), points.__getitem__, own=middle())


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
    steps, moves = {}, in_the_wind("up")
    for u, w, corners in sail_cells():
        m = steps.setdefault(min(SAIL_STEPS, round(SAIL_STEPS * shine(u, w) * weave(u, w))), Mesh())
        with m.part("lit", False), moves(m):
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
            moves = in_the_wind(look)
            for u, w, corners in sail_cells(look):
                with moves(m):
                    m.quad(*corners, tone(CANVAS, 0.12 * round(weave(u, w, look) / 0.12)))


def stage_hulls(m):
    """The two boats that carry the stage, bow to the pier: the mast of the outer one goes through her forward thwart."""
    for k, (s, n, *size, strake, bottom) in enumerate(S["boats"]):
        h = big_hull(*on_stage(s, n, 0)[:2], ALONG + math.pi, size, S["thwarts"][k])
        workboat(m, h, strake, bottom, 40 + k)
        with m.part("wood", False):
            deck_mat(m, h)
            for t in S["thwarts"][k]:                                                # a block under each end of a thwart
                riser(m, h, fleet.BASE, h.edge(t)[1] - 0.10, (t - 0.05, t + 0.05))
            for t in S["tyres"][k]:
                hung_tyre(m, h, t, 1)


def on_the_boats(m):
    """What stands on the two boats: the floor, the mast with its stays, the box of tools."""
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


def drum(m):
    """The drum of the festival before its player's seat: a barrel of staves with a skin at each end held by a row of tacks, on a stand of two crossed frames, the near skin turned up to him."""
    d = S["drum"]
    s, n, turn, _plays = next(p for p in S["players"] if p[3] == "drum")
    look = math.sin(math.radians(turn)) * D + math.cos(math.radians(turn)) * N       # the way he looks
    tilt = math.radians(d["tilt"])
    axis = np.array([*(-math.cos(tilt) * look), math.sin(tilt)])                     # out of the skin he strikes
    side = np.array([-look[1], look[0], 0.0])
    up = np.cross(side, axis)
    up *= math.copysign(1.0, up[2])
    mid = np.array(on_stage(s, n, DECK + d["high"])) + np.array([*(d["ahead"] * look), 0.0])
    count, half = d["staves"], 0.5 * d["long"]

    def ring(along, r):
        return [mid + along * axis + r * (math.cos(a) * side + math.sin(a) * up) for a in (2 * math.pi * (k + 0.5) / count for k in range(count))]

    def skin_of(points, way):                                                        # the hide, darker where the sticks fall
        worn, dark = d["worn"]
        centre = sum(points) / count
        for a, b in zip(points, points[1:] + points[:1]):
            if np.dot(np.cross(a - centre, b - centre), way) < 0.0:
                a, b = b, a
            a1, b1 = centre + worn * (a - centre), centre + worn * (b - centre)
            m.tri(tuple(centre), tuple(a1), tuple(b1), tone(d["skin"], dark))
            m.quad(tuple(a1), tuple(a), tuple(b), tuple(b1), d["skin"])

    def shell(low, high, colours):
        for k in range(count):
            a, b, c, e = low[k], low[(k + 1) % count], high[(k + 1) % count], high[k]
            if np.dot(np.cross(b - a, c - a), 0.25 * (a + b + c + e) - mid) < 0.0:
                a, b, c, e = b, a, e, c
            m.quad(tuple(a), tuple(b), tuple(c), tuple(e), colours[k % len(colours)])

    rows = [(t * half, d["head"] + (d["belly"] - d["head"]) * (1.0 - t * t)) for t in (-0.86, -0.5, 0.0, 0.5, 0.86)]
    loops = [ring(*row) for row in rows]
    with m.part("wood", False):
        for low, high in zip(loops, loops[1:]):
            shell(low, high, d["wood"])
        for b in (1, -1):                                                            # the stand: a frame on each side, its legs crossed under the belly
            for e in (1, -1):
                foot = np.array([*(mid[:2] + 0.25 * e * look + b * (d["belly"] + 0.025) * side[:2]), DECK])
                head = np.array([*(mid[:2] - 0.20 * e * look + b * (d["belly"] + 0.025) * side[:2]), DECK + d["high"] - 0.02 - 0.10 * e])
                m.tube(tuple(foot), tuple(head), 0.024, 0.022, d["stand"], n=6)
        for e in (1, -1):
            foot = mid[:2] + 0.14 * e * look
            m.tube((*(foot + (d["belly"] + 0.04) * side[:2]), DECK + 0.11), (*(foot - (d["belly"] + 0.04) * side[:2]), DECK + 0.11), 0.018, 0.018, d["stand"], n=6)
    with m.part("wood", False):                                                      # the skins, drawn over the edge of the barrel: hide keeps the warmth of wood at night, cloth does not
        for b in (1, -1):
            edge = ring(b * half, d["head"] + 0.004)
            shell(ring(0.80 * b * half, d["head"] + 0.022), edge, (tone(d["skin"], 0.9),))
            skin_of(edge, b * axis)
    with m.part("iron", False):
        for b in (1, -1):
            for p in ring(0.88 * b * half, d["head"] + 0.020):
                m.box(tuple(p), (0.022, 0.022, 0.022), ALONG, IRON)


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


def public_hull(m, k):
    """The public's boat k: the hull, the thwarts the people sit on, and what lies in her stern."""
    (x, y), way, size = public_place(k)
    strake, bottom = PUBLIC["boats"][k][6:]
    h = big_hull(x, y, way, size, ())
    look = workboat(m, h, strake, bottom, 50 + k)
    with m.part("wood", False):
        riser(m, h, look, FLOOR * size[2] + PUBLIC["high"] - 0.035)
        for u in PUBLIC["thwarts"]:
            thwart(m, h, look, 2 * u / size[0], FLOOR * size[2] + PUBLIC["high"] - 0.035)
        for thing, *where in PUBLIC["stern"][k]:
            stow(m, h, look, thing, where)


def public_lanterns(k):
    """The places of the lanterns on the rails and on the foredeck of the public's boat k, which are the island's lights."""
    (x, y), way, size = public_place(k)
    long, beam, depth, bow = size
    put = Hull(x, y, way, fleet.YARD).put
    t = 0.66                                                                         # on the foredeck
    gunwale = hull_section(t, beam, depth, bow)[1]
    tops = [put((0.5 * t * long, 0, gunwale + 0.34))]
    for t in PUBLIC["lanterns"]:
        half, gunwale, _keel = hull_section(t, beam, depth, bow)
        tops += [put((0.5 * t * long, side * (half + 0.18), gunwale - 0.02)) for side in (1, -1)]
    return tops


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
    x, y, z = on_stage(*S["practice"][:2], DECK)                                       # the lantern on the boards: an iron cage with its light
    lamp = G.At(m, (x, y, z), ALONG)
    lamp.lathe("iron", 0.0, 0.0, ((0.0, 0.0), (0.11, 0.0), (0.09, 0.04)), IRON, n=8)
    lamp.lathe("iron", 0.0, 0.0, ((0.12, 0.27), (0.05, 0.36), (0.0, 0.38)), IRON, n=8)
    lamp.line("iron", ((-0.09, 0.0, 0.28), (-0.07, 0.0, 0.46), (0.07, 0.0, 0.46), (0.09, 0.0, 0.28)), 0.007, IRON, n=4)
    with m.part("lit", False):
        m.cyl((x, y), 0.08, 0.095, z + 0.04, z + 0.27, G.LAMP_PAPER, n=8, cap=False, e=0.9)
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


def practice_light():
    """The light of the lantern on the boards (made_ready), over its flame so that the boards are not the brightest place."""
    s, n, reach, strength = S["practice"]
    return (*on_stage(s, n, DECK + 0.6), reach, strength, 0.08, ("noon", "festival", "storm"))


def lights():
    """The lamps of the stage and the one of the public's boats, as harbour.town_lamps gives a lamp: (x, y, z, range, intensity, flicker, the states it is dark in). They burn on the festival night alone, which makes them lights of the sail (src/scene/Lamps.h TownLamps)."""
    return [(*on_stage(s, n, z), reach, strength, 0.03, dark) for s, n, z, reach, strength, dark in S["lamps"]] + [(*PUBLIC["lamp"], 0.03, S["lamps"][0][5])]


# ---------------------------------------------------------------------------------------------------- the storm night

def lost_hull(m, w, solid=False):
    """A boat of spec.STAGE_STORM where it lies, built as the fishing boats are (boats.py); `solid`: its closed hull stops a body."""
    long, beam, depth, bow = w["size"]
    strake, bottom, inner = w["look"]
    local, h = Mesh(), big_hull(0.0, 0.0, 0.0, w["size"], fleet.LOST["thwarts"], 0.5)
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


def thrown_hull(m):
    """The boat of the public that the storm threw on the quay; solid."""
    lost_hull(m, STORM["thrown"], solid=True)


def adrift():
    """What the storm night has left of the stage on the water, each a body of its own on the swell: (what builds it, whether it is a hull, x, y, the share of the swell it takes)."""
    out = []
    for name in ("sail", "sunk", "capsized"):
        x, y, _z = STORM[name]["at"]
        out.append((functools.partial(lost_hull, w=STORM[name]), True, x, y, STORM[name]["swell"]))
    out.append((torn_sail, False, *STORM["sail"]["at"][:2], STORM["sail"]["swell"]))
    out.append((raft, False, *STORM["raft"][:2], 1.0))
    return out + [(functools.partial(loose_board, board=b), False, *b[:2], 1.0) for b in STORM["boards"] if b[2] < 0.0]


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
    wind = np.array([math.cos(math.radians(y["blown"])), math.sin(math.radians(y["blown"])), 0.0])

    def flown(f, g, long, a, b):
        """On a rag that flies: f across it, from `a` to `b` of the yard, g out from the yard; it narrows to its torn end, which is wet and sinks."""
        p = top + (low - top) * (a + (b - a) * (f + (0.25 - f) * 0.7 * g))
        return tuple(p + wind * long * g * (0.86 + 0.14 * math.sin(11 * f + a * 40)) - (0.0, 0.0, 0.22 * long * g * g))

    tones = [tone((0.62, 0.50, 0.32), k) for k in (1.0, 0.92, 1.05)]
    with m.part("cloth", False):
        a, b, long = y["wet"]
        for i in range(4):
            for j in range(12 - (i * 5 % 3)):                                        # the hem is ragged
                m.quad(*(point(p / 4, r / 12, long, a, b) for p, r in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))), tones[i % 3])
        for k, (a, b, long) in enumerate(y["rags"]):
            cols, rows = max(2, round(40 * (b - a))), round(6 * long)
            free = {flown(i / cols, j / rows, long, a, b): j / rows * long * (0.86 + 0.14 * math.sin(11 * i / cols + a * 40)) for i in range(cols + 1) for j in range(rows + 1)}
            with m.hung(M.PENNANT, wind, free.__getitem__, own=(0.3 * k, 0.0)):                # (the yard is upright: their places in plan are one)
                for i in range(cols):
                    for j in range(rows - (i * 5 + k) % 3):
                        m.quad(*(flown(p / cols, r / rows, long, a, b) for p, r in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))), tones[(i + k) % 3])


def washed_crates(m):
    """The crates of the fair that the wave left under the bow of the thrown boat; solid."""
    rng = np.random.default_rng(5)
    for x, y, turn, size, kind in STORM["crates"]:
        t = math.radians(turn)
        place = lambda u, v, x=x, y=y, t=t: (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t))
        foot = quay_top(x, y)
        fair_crate(m, (place, t, foot), size, kind, tone(PLANK, 0.8), (True,) * 4, True, rng)
        with m.collider():
            m.box((x, y, foot + 0.5 * size[2]), size, t, PLANK)


def spilled_nets(m):
    """The nets of the thrown boat, wet, heaped along the line on which it lies."""
    for x, y, turn, size, seed in STORM["nets"]:
        heaped_net(m, (x, y, quay_top(x, y) + 0.01), math.radians(turn), size, np.random.default_rng(seed), fleet.BASE["net"], fleet.BASE["cork"], every=0.10)


def wrack(m):
    """The bank of weed and silt the wave left round the hull on the quay, along the line where she touches the stones: highest against the planks, ragged at its foot. Without it the dark of the
    contact is missing, and a hull that stands on the ground seems to hover."""
    w, k = STORM["thrown"], STORM["wrack"]
    local = Mesh()
    lost_hull(local, w)
    wood = local.arrays()[0]
    grid = np.random.default_rng(3).dirichlet((1, 1, 1), 24)                         # points all over the planks, their corners lie far apart
    wood = np.einsum("kj,njd->nkd", grid, wood).reshape(-1, 3)
    low = wood[wood[:, 2] < spec.QUAY_Z + k["under"]]
    foot = MultiPoint(low[:, :2]).convex_hull.segmentize(0.12)
    ring = np.array(foot.exterior.coords)[:-1]
    out = ring - np.array(foot.centroid.coords[0])
    out /= np.linalg.norm(out, axis=1)[:, None]
    rng = np.random.default_rng(8)
    uneven = rng.uniform(0.0, 1.0, len(ring))
    uneven = 0.25 * np.roll(uneven, 1) + 0.5 * uneven + 0.25 * np.roll(uneven, -1)          # rounded clumps, no teeth
    reach = k["wide"] * (0.35 + 0.9 * uneven)
    rows = [[(*q, quay_top(*q) + z) for q, z in zip(ring + out * (f * reach)[:, None], high * (0.7 + 0.6 * uneven))] for f, high in ((-0.9, k["high"]), (0.1, 0.75 * k["high"]), (0.6, 0.3 * k["high"]), (1.0, 0.0))]
    with m.part("cloth", False):
        for e, (inner, outer) in enumerate(zip(rows, rows[1:])):
            for i in range(len(ring)):
                j = (i + 1) % len(ring)
                m.quad(outer[j], outer[i], inner[i], inner[j], tone(k["look"][(i // 3 + e) % len(k["look"])], (0.7, 0.9, 1.1)[e]))


def loose_board(m, board):
    """A board of the floor, on the water or on the quay."""
    k, (x, y, z, long, turn) = STORM["boards"].index(board), board
    with m.part("wood", False):
        m.box((x, y, z), (long, 0.2, S["plank"]), math.radians(turn), tone(PLANK, 0.8 + 0.05 * (3 * k % 5)))


def raft(m):
    """A piece of the floor adrift on its bearers."""
    x, y, sea, turn, longs = STORM["raft"]
    t = math.radians(turn)
    wide = 0.24
    with m.part("wood", False):
        for a in (-0.6, 0.6):
            m.box((x + a * math.cos(t), y + a * math.sin(t), sea + 0.03), (0.14, wide * len(longs), 0.14), t, tone(POST, 0.85))
        for k, long in enumerate(longs):
            b = wide * (k - 0.5 * (len(longs) - 1))
            m.box((x - b * math.sin(t), y + b * math.cos(t), sea + 0.125), (long, wide - 0.015, S["plank"]), t, tone(PLANK, (0.95, 0.85, 1.0, 0.9)[k % 4]))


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


def washed_in(m):
    """What the wave left in the thrown boat: she holds water up to the lowest place of her rim, level however she lies, on it floats a tub, and an oar that broke
    leans out over the rail."""
    w, k = STORM["thrown"], STORM["washed_in"]
    h = big_hull(0.0, 0.0, 0.0, w["size"], (), 0.5)
    floor = FLOOR * h.b["depth"]
    at = lambda t, up, side: turned(h.within(t, up, side, 0.05), w)
    ts = np.linspace(-0.97, 0.56, 30)
    low = min((-1, 1), key=lambda side: turned((0.0, side, 0.0), w)[2])              # the side she lies on
    level = min(at(t, h.edge(t)[1], low)[2] for t in ts) - k["under"]
    rows = []
    for t in ts:                                                                     # down the low side, over the floor and up the other: where that line dips under the water and comes out
        rim = h.edge(t)[1]
        line = np.array([at(t, up, low) for up in np.linspace(rim, floor, 9)] + [at(t, up, -low) for up in np.linspace(floor, rim, 9)])
        wet = np.nonzero(line[:, 2] < level)[0]
        if len(wet):
            ends = ((wet[0] - 1, wet[0]), (wet[-1] + 1, wet[-1]))
            rows.append([line[a] + (line[b] - line[a]) * (line[a][2] - level) / (line[a][2] - line[b][2]) for a, b in ends])
    with m.part("cloth", False):
        for (a, b), (c, d) in zip(rows, rows[1:]):
            m.quad(*(tuple(p) for p in ((a, c, d, b) if low < 0 else (b, d, c, a))), k["look"])

    def afloat(t, across):
        """The point of the water at the part t of the boat's length, `across` from her low side."""
        a, b = rows[int(np.argmin(np.abs(ts[:len(rows)] - t)))]
        return a + (b - a) * across
    own = types.SimpleNamespace(put=tuple)                                           # what floats lies as the water does, not as she
    look = dict(fleet.BASE, sheer=w["look"][0])
    with m.part("wood", False):
        t, across, r, tall, turn = k["tub"]
        c, q = afloat(t, across), math.radians(turn)
        way, side = np.array([math.cos(q), math.sin(q), -0.12]), np.array([-math.sin(q), math.cos(q), 0.0])
        ring = lambda e, g: [c + way * e * tall + side * g * r * math.cos(a) + (0.0, 0.0, g * r * math.sin(a) + 0.02) for a in np.linspace(0, 2 * math.pi, 15)]
        shape = ((0.0, 0.0, 0.8), (0.0, 0.86, 0.8), (0.25, 0.90, 1.0), (0.25, 0.94, 0.45), (0.38, 0.95, 0.45), (0.38, 0.92, 1.0), (0.78, 0.97, 1.0), (0.78, 1.01, 0.45), (0.92, 1.02, 0.45), (0.92, 0.98, 1.0),
                 (1.0, 1.0, 1.1), (1.0, 0.9, 0.9), (0.08, 0.76, 0.5), (0.08, 0.0, 0.4))                                                      # along it, its radius, the tone: the outside with two hoops, the rim, the inside
        for (e0, g0, _c), (e1, g1, col) in zip(shape, shape[1:]):
            A, B = ring(e0, g0), ring(e1, g1)
            for a0, a1, b1, b0 in zip(A, A[1:], B[1:], B):
                m.quad(*(tuple(p) for p in (a0, a1, b1, b0)), tone(look["crate"], col))
        t0, out, (t1, c1) = k["oar"]
        b = afloat(t1, c1)
        rest = at(t0, h.edge(t0)[1], low) + (0.0, 0.0, h.kind["rail_thick"] + 0.05)                                 # on the low rail, the torn end out over the quay
        a = rest + (rest - b) / np.linalg.norm(rest - b) * out
        oar(m, own, a, b, look["spar"], look["sheer"])
        d = (a - b) / np.linalg.norm(a - b)
        round_pole(m, own, a, a + 0.10 * d + (0.0, 0.0, 0.015), 0.022, 0.003, tone(fleet.BARE, 1.15), n=5)          # the torn end, pale


def washed_up(m):
    """The soft heaps at the foot of the thrown boat and what lies in it, lit round as the hulls are: face by face each net was a pile of shards, some of them bright with the wet sky."""
    spilled_nets(m)
    wrack(m)
    washed_in(m)


def broken(m):
    """What the storm night has left of the stage (spec.STAGE_STORM) on the quay, beside the hull."""
    for board in STORM["boards"]:
        if board[2] > 0.0:
            loose_board(m, board)
    washed_crates(m)
    for lantern in STORM["lanterns"]:
        fallen_lantern(m, *lantern)
