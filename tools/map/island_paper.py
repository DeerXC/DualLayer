"""island_paper.py - the island on paper: the checks of island_spec.py and its pictures (docs/DESIGN.md 7.9, 11 and 12, step 1).

    python tools/dlmap.py island          the checks, docs/images/island/island_paper.png and island_harbour.png

The walk is a search over every state the player can be in (place, moment, what has been done), from the quay in B. A switch is free except
where it is refused; a way of one moment is walked only in it; a one-way way only forward. On it hang the rules of 7.9 and 3.4. A rule named
in island_spec.UNDER_REVIEW that fails is printed as a finding for the author and does not fail the gate; any other failure does. Lines of
sight are rays over the rock; houses are not counted (they are judged in clay).
"""
import collections
import configparser
import math
import os

import island_spec as isl
from checks import Report

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BODY_REACH = 0.75                # metres a jump's flight gains from the width of the body at take-off and landing


class Paper(Report):
    """A Report that keeps a failed rule of UNDER_REVIEW apart, as a finding."""

    def __init__(self):
        super().__init__()
        self.found = []
        self.reviewed = set()

    def rule(self, key, ok, what):
        if key in isl.UNDER_REVIEW:
            self.total += 1
            self.reviewed.add(key)
            if not ok:
                self.found.append("%s: %s" % (key, what))
            return bool(ok)
        return self(ok, what)


def body_jump():
    """The jump of config/default.ini [player] (the built-in values without it): height, the furthest gap, and whether the file was read."""
    v = {"jump_height": 1.5, "gravity": 27.5, "fall_gravity_scale": 1.25, "air_speed_max": 4.6}
    cfg = configparser.ConfigParser(inline_comment_prefixes=("#",))
    found = bool(cfg.read(os.path.join(REPO, "config", "default.ini"), encoding="utf-8")) and cfg.has_section("player")
    if found:
        for k in v:
            if cfg.has_option("player", k):
                v[k] = cfg.getfloat("player", k)
    h, g = v["jump_height"], v["gravity"]
    flight = math.sqrt(2 * h / g) + math.sqrt(2 * h / (g * v["fall_gravity_scale"]))
    return h, v["air_speed_max"] * flight + BODY_REACH, found


def xyz(p):
    _n, _l, bearing, y, out = isl.PLACES[p]
    return isl.at(bearing, y, out)


def eye_at(p):
    x, z, y = xyz(p)
    return (x, z, max(y, isl.ground(x, z)) + isl.EYE_OVER.get(p, isl.EYE))


def sight(eye, target):
    """True when the line from `eye` to `target` ((x, z, y)) passes over the rock."""
    (x0, z0, y0), (x1, z1, y1) = eye, target
    n = max(8, int(math.hypot(x1 - x0, z1 - z0)))
    for i in range(1, n):
        f = i / n
        if isl.ground(x0 + (x1 - x0) * f, z0 + (z1 - z0) * f) > y0 + (y1 - y0) * f + 0.3:
            return False
    return True


def road_path(a, b):
    """Points of the road from `a` to `b`: the bearing turns and the height climbs evenly, on the dome."""
    _n, _l, b0, y0, o0 = isl.PLACES[a]
    _m, _k, b1, y1, o1 = isl.PLACES[b]
    if b1 < b0:
        b1 += 360.0
    return [isl.at(b0 + (b1 - b0) * i / 200, y0 + (y1 - y0) * i / 200, o0 + (o1 - o0) * i / 200) for i in range(201)]


def first_frame():
    """The angles the things of the first frame span from the eye at the start (local START_AT), and the camera's field (config fov_deg, 16:9)."""
    cfg = configparser.ConfigParser(inline_comment_prefixes=("#",))
    cfg.read(os.path.join(REPO, "config", "default.ini"), encoding="utf-8")
    vfov = cfg.getfloat("camera", "fov_deg", fallback=70.0)
    hfov = math.degrees(2 * math.atan(math.tan(math.radians(vfov) / 2) * 16 / 9))
    ex, ez = isl.HARBOUR_ORIGIN[0] + isl.START_AT[0], isl.HARBOUR_ORIGIN[1] + isl.START_AT[1]
    ey = isl.QUAY_Y + isl.EYE
    yaws, pitches = [], []
    for t in isl.FIRST_FRAME[1]:
        x, z, y = isl.THINGS[t]
        yaws.append(math.degrees(math.atan2(x - ex, z - ez)))
        pitches.append(math.degrees(math.atan2(y - ey, math.hypot(x - ex, z - ez))))
    yaws.sort()
    gaps = [(yaws[(i + 1) % len(yaws)] - yaws[i]) % 360 for i in range(len(yaws))]
    return 360 - max(gaps), max(pitches) - min(pitches) + 2.0, hfov, vfov


def path_length(pts):
    return sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))


# ------------------------------------------------------------------------------------------------------------------------------- the walk
def explore():
    """Every state (place, moment, done) reached from the start, and its edges."""
    first = (isl.START, isl.START_MOMENT, frozenset())
    seen, todo, edges = {first}, [first], collections.defaultdict(set)
    while todo:
        place, moment, done = todo.pop()
        nxt = []
        for a, (at_place, at_moment, held) in isl.ACTS.items():
            if a not in done and at_place == place and at_moment == moment and (held is None or "held " + a in done):
                nxt.append((place, moment, done | {a}))
            if held == (place, moment) and "held " + a not in done and a not in done:
                nxt.append((place, moment, done | {"held " + a}))
        other = "A" if moment == "B" else "B"
        if isl.REFUSED.get(place) != other:
            nxt.append((place, other, done))
        for a, b, _k, moments, one_way, needs in isl.WAYS:
            if moment in moments and (needs in (None, "lantern") or needs in done):
                if a == place:
                    nxt.append((b, moment, done))
                elif b == place and not one_way:
                    nxt.append((a, moment, done))
        for s in nxt:
            edges[(place, moment, done)].add(s)
            if s not in seen:
                seen.add(s)
                todo.append(s)
    return seen, edges


def _answered(done):
    return {d for d in done if d in isl.QUESTIONS}


def _looped(level, ways):
    """True when a way that touches `level` lies on a cycle of the ways (both moments together)."""
    lv = {p: v[1] for p, v in isl.PLACES.items()}
    pairs = sorted({tuple(sorted((a, b))) for a, b, *_ in ways})
    for i, (a, b) in enumerate(pairs):
        if level not in (lv[a], lv[b]):
            continue
        adj = collections.defaultdict(set)
        for u, v in pairs[:i] + pairs[i + 1:]:
            adj[u].add(v)
            adj[v].add(u)
        todo, got = [a], {a}
        while todo:
            u = todo.pop()
            for v in adj[u] - got:
                got.add(v)
                todo.append(v)
        if b in got:
            return True
    return False


# ------------------------------------------------------------------------------------------------------------------------------- the checks
def check_island():
    check = Paper()
    P, names = isl.PLACES, set(isl.PLACES)
    jump, gap, _ = body_jump()
    lv = {p: v[1] for p, v in P.items()}

    # the data is whole
    check(len(P) == 23, "23 places (DESIGN 7.3): %d" % len(P))
    check(len(isl.HERO) == 7 and set(isl.HERO) <= names, "seven hero buildings at places of the plan (7.6)")
    for a, b, kind, moments, _o, needs in isl.WAYS:
        check(a in names and b in names and moments in ("A", "B", "AB"), "way %s-%s: its places or moments" % (a, b))
        check(needs in (None, "lantern") or needs in isl.ACTS, "way %s-%s needs %s, which is not an act" % (a, b, needs))
    for p, (_n, level, _b, y, _o) in P.items():
        lo, hi, _side = isl.LEVELS[level]
        check(lo - 0.5 <= y <= hi + 0.5, "%s stands at %.1f m, outside its level %s" % (p, y, level))
        x, z, _y = xyz(p)
        check(math.hypot(x / isl.HALF_X, z / isl.HALF_Z) <= 1.3, "%s lies on the island or its harbour" % p)

    # 7.4: why a way of one moment is missing in the other
    why = {(a, b, m): c for a, b, m, c, _t in isl.WHY}
    for (a, b, m), cause in why.items():
        own = isl.CAUSES_A if m == "A" else isl.CAUSES_B
        made = cause in isl.CAUSES_B and m == "A"                      # a way that exists only because of B (a ruin) is missing in A
        check(cause in own or made, "%s-%s is closed in %s by '%s': not a thing of %s (7.4)" % (a, b, m, cause, "the evening" if m == "A" else "twelve years"))
    open_in = collections.defaultdict(set)
    for a, b, _k, moments, _o, needs in isl.WAYS:
        open_in[(a, b)] |= set(moments)
    for (a, b), ms in open_in.items():
        for m in "AB":
            if m not in ms:
                check((a, b, m) in why, "way %s-%s is not open in %s and nothing says why (7.4)" % (a, b, m))
    for m, cause in isl.CAUSEWAY_END.items():
        check(cause in (isl.CAUSES_A if m == "A" else isl.CAUSES_B), "the causeway ends in %s for a reason of %s (7.9)" % (m, m))
    first = [w for w in isl.WAYS if isl.START in w[:2] and isl.START_MOMENT not in w[3] and w[5] is None]
    check(first, "a way from the start is closed in %s and open in the other moment: the switch taught (T1)" % isl.START_MOMENT)

    # 7.9 and 3.4: the walk with no question answered
    seen, edges = explore()
    free = {s for s in seen if not _answered(s[2])}
    reached = {s[0] for s in free}
    check(names - set(isl.RESULT_PLACES) <= reached, "every place is reached with no question answered: %s" % ", ".join(sorted(names - set(isl.RESULT_PLACES) - reached)))
    for r in isl.RESULT_PLACES:
        check(all(_answered(s[2]) for s in seen if s[0] == r), "%s is reached only after a question" % r)
    for a, (p, m, _h) in isl.ACTS.items():
        check(any(s[0] == p and s[1] == m for s in free), "the act %s at %s in %s is reached with no question answered" % (a, p, m))
    for q in isl.QUESTIONS:
        check(any(q in s[2] and _answered(s[2]) == {q} for s in seen), "%s is answered with no other question answered (3.4)" % q)
    for q in isl.OPENS_A_WAY:
        check(any(w[5] == q for w in isl.WAYS), "%s opens a way in B (8)" % q)
    for q in isl.QUESTIONS:
        n = 0
        for cq, p, m, kind, needs, what in isl.CLUES:
            if cq != q:
                continue
            if kind == "free":
                ok = any(s[0] == p and s[1] in m and (needs in (None, "lantern") or needs in s[2]) for s in free)
                check(ok, "the clue of %s at %s in %s (%s) is reached with no question answered" % (q, p, m, what))
                n += ok
            else:
                check(all(needs in s[2] for s in seen if s[0] == p and s[1] in m), "the reward at %s is reached only after %s" % (p, needs))
        check(n >= 2, "%s has at least two clues that need nothing (3.4): %d" % (q, n))

    back = collections.defaultdict(set)
    for s, out in edges.items():
        for t in out:
            back[t].add(s)
    alive, todo = {s for s in seen if s[0] == isl.GOAL}, [s for s in seen if s[0] == isl.GOAL]
    while todo:
        s = todo.pop()
        for r in back[s] - alive:
            alive.add(r)
            todo.append(r)
    lost = sorted({"%s in %s" % (s[0], s[1]) for s in seen - alive})
    check(not lost, "no state loses the way to the lighthouse: %s" % ", ".join(lost[:6]))

    # 7.9: the spiral, walked switching only at L4; its stretches
    road = {}
    for a, b, k, m, _o, n in isl.WAYS:
        if k == "road" and n is None:
            road[(a, b)] = road[(b, a)] = m
    walked = False
    for m0 in "AB":
        m, ok = m0, True
        for a, b in zip(isl.ROAD, isl.ROAD[1:]):
            if m not in road.get((a, b), ""):
                if a == "L4" and road.get((a, b)):
                    m = road[(a, b)][0]
                else:
                    ok = False
                    break
        walked |= ok
    check(walked, "the spiral is walked from the quay to the lighthouse switching only at L4 (7.9)")
    plain = any(all(m in road.get((a, b), "") for a, b in zip(isl.ROAD, isl.ROAD[1:])) for m in "AB")
    check(not plain, "the spiral asks for a switch half way at L4: it is not walked in one moment (7.1, 7.4)")
    total = 0.0
    for a, b in zip(isl.ROAD, isl.ROAD[1:]):
        pts = road_path(a, b)
        d = path_length(pts)
        total += d
        rise = abs(pts[-1][2] - pts[0][2])
        check(math.degrees(math.asin(min(1.0, rise / max(d, 1e-6)))) <= isl.ROAD_SLOPE, "the road %s-%s is steeper than %.0f degrees" % (a, b, isl.ROAD_SLOPE))
        check(d <= isl.ROAD_GAP, "the road %s-%s is %.0f m without a place (7.9: %.0f m)" % (a, b, d, isl.ROAD_GAP))
    check(isl.ROAD_LENGTH[0] <= total <= isl.ROAD_LENGTH[1], "the spiral is %.0f m (7.3: about 380)" % total)
    for a, b, kind, _m, _o, _n in isl.WAYS:
        if kind in ("stair", "short"):
            pa, pb = xyz(a), xyz(b)
            flat, rise = math.hypot(pa[0] - pb[0], pa[1] - pb[1]), abs(pa[2] - pb[2])
            limit = isl.STAIR_SLOPE if kind == "stair" else 27.0
            check(flat >= 2.0 and math.degrees(math.atan2(rise, flat)) <= limit, "the %s %s-%s rises %.0f m in %.0f m (%.0f degrees at most)" % (kind, a, b, rise, flat, limit))
            check(flat <= isl.SHORT_LENGTH, "the %s %s-%s is %.0f m long" % (kind, a, b, flat))

    # 7.9: a loop and a crossing of the moments on every level; dead ends
    for level in isl.LEVELS:
        usable = [w for w in isl.WAYS if w[5] in (None, "lantern", "T2")]
        check.rule("loop " + level, _looped(level, usable), "the %s has a loop" % level)
        cross = [w for w in usable if w[3] != "AB" and level in (lv[w[0]], lv[w[1]])]
        check.rule("cross " + level, bool(cross), "the %s has a place where the moments must be crossed" % level)
    for p, gift in isl.DEAD_ENDS.items():
        if gift == "view":
            ok = any(v[0] == p for v in isl.REVEALS.values())
        else:
            ok = any(c[1] == p for c in isl.CLUES)
        check.rule("dead end " + p, ok, "the dead end at %s gives a %s (7.7)" % (p, gift))

    # 7.9 and 10.6: what is seen
    for r, (p, shows, tight) in isl.REVEALS.items():
        check(any(tight in w[:2] and p in w[:2] for w in isl.WAYS), "reveal %s at %s comes after %s, next to it" % (r, p, tight))
        for t in shows:
            check.rule("reveal %s %s" % (r, t), sight(eye_at(p), isl.THINGS[t]), "reveal %s at %s sees %s over the rock" % (r, p, t))
    p, shows = isl.FIRST_FRAME
    for t in shows:
        check(sight(eye_at(p), isl.THINGS[t]), "the first frame at %s sees %s" % (p, t))
    hspan, vspan, hfov, vfov = first_frame()
    check(hspan <= hfov - 2 * isl.FRAME_MARGIN and vspan <= vfov - 2 * isl.FRAME_MARGIN,
          "the first frame holds %s in one view: %.0f by %.0f degrees, the camera shows %.0f by %.0f (10.6)" % (", ".join(shows), hspan, vspan, hfov, vfov))

    # sizes against the body (11)
    check(isl.HEAP_HEIGHT > jump + 0.3, "the heap (%.1f m) is not jumped (%.1f m)" % (isl.HEAP_HEIGHT, jump))
    check(isl.PIER_GAP > gap + 0.5, "the gap of the pier (%.1f m) is wider than the furthest jump (%.1f m)" % (isl.PIER_GAP, gap))
    check(isl.OFFICE_DOOR > jump + 0.3 and isl.CRATE_STONE <= 1.2 and isl.OFFICE_DOOR - isl.CRATE_STONE <= 1.2, "the stone of the crate makes the office door two steps; without it the door is not jumped")

    # the harbour of slice a
    x0, x1, z0, z1 = isl.QUAY
    check(x0 <= isl.GATE_X < isl.HEAP[0] < isl.HEAP[1] < min(isl.START_AT[0], isl.SEA_STAIR_X) and max(isl.START_AT[0], isl.SEA_STAIR_X) < isl.OFFICE[0] < isl.SLIPWAY[0] < isl.WAREHOUSE_LANE[0] <= x1,
          "along the quay from west to east: the gate, the heap, the start and the sea stair, the office, the slipway, the warehouse lane")
    check(isl.HEAP[1] - isl.HEAP[0] >= 3 and z0 < isl.START_AT[1] < z1, "the heap is a wall across the quay from the water to the rock, and the start is on the quay")
    check(abs(isl.OFFICE[1] - isl.SLIPWAY[0]) < 0.01 and isl.OFFICE[2] <= isl.SHALLOWS_Z <= isl.OFFICE[3] and isl.SLIPWAY[2] < isl.SHALLOWS_Z < z0 + 4,
          "the crate stops in the shallows of the slipway beside the upper door of the office (T2)")
    check(isl.OFFICE[0] <= isl.PIER[0] < isl.PIER[1] <= isl.OFFICE[1] and isl.PIER[2] < z0 - isl.PIER_GAP - 10, "the pier runs from the office out over the water (T3)")
    ox, oz = isl.HARBOUR_ORIGIN
    ix0, ix1, iz0, iz1 = isl.INNER
    local = {"H2": (isl.GATE_X + 2, z1 - 2), "K1": ((ix0 + ix1) / 2, (iz0 + iz1) / 2), "H3": ((isl.OFFICE[0] + isl.OFFICE[1]) / 2, (isl.OFFICE[2] + isl.OFFICE[3]) / 2),
             "H5": ((isl.SLIPWAY[0] + isl.SLIPWAY[1]) / 2, isl.SLIPWAY[3]), "H1": isl.START_AT}
    for p, (lx, lz) in local.items():
        px_, pz_, _py = xyz(p)
        check(math.hypot(px_ - ox - lx, pz_ - oz - lz) < 12.0, "%s of the harbour drawing lies within 12 m of %s on the plan" % (p, p))
    check(ix1 <= isl.GATE_X + 0.01 and ix0 < isl.WRECK[0] < ix1 and isl.WRECK[1] < iz0 and isl.ground(ox + isl.WRECK[0], oz + isl.WRECK[1]) < -1.0,
          "the gate closes the mouth of the inner harbour and the wreck lies in deep water outside it (8.2)")
    check(isl.ground(ox + (ix0 + ix1) / 2, oz + (iz0 + iz1) / 2) < 0.0, "the inner harbour is water")
    for k in isl.READINGS:
        check(any(k in str(v) for v in (isl.WAYS, isl.READINGS)), "reading %s is used" % k)
    for k in isl.UNDER_REVIEW:
        check(k in check.reviewed, "the finding %s names a rule that is checked" % k)
        check(k not in check.reviewed or any(f.startswith(k + ":") for f in check.found), "the finding %s holds now: take it out of UNDER_REVIEW" % k)
    hx, hz = isl.HARBOUR_ORIGIN
    check(isl.ground(hx, hz) <= isl.LEVELS["harbour"][1] and abs(isl.QUAY_Y - isl.PLACES[isl.START][3]) < 0.01, "the harbour of slice a stands at the start, on the shore")
    return check


# ------------------------------------------------------------------------------------------------------------------------------- the pictures
COLOURS = {"AB": "#5a5148", "A": "#d9861c", "B": "#3b45a8"}


def _figure(size):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=size, dpi=100)
    fig.patch.set_facecolor("#f4ecdf")
    return plt, fig, ax


def draw_island(out):
    import numpy as np
    plt, fig, ax = _figure((15, 12.5))
    ax.set_facecolor("#8fb3cf")
    ax.set_aspect("equal")
    X, Z = np.meshgrid(np.linspace(-130, 130, 261), np.linspace(-110, 125, 236))
    G = np.vectorize(isl.ground)(X, Z)
    ax.contourf(X, Z, G, levels=[0, 4, 14, 24, 32, 42.5], colors=["#e3d6b8", "#d9c9a6", "#cdbb94", "#c0ad84", "#b29f76"])
    ax.contour(X, Z, G, levels=np.arange(2, 42, 2), colors="#7d6c58", linewidths=0.4, alpha=0.6)
    for a, b in zip(isl.ROAD, isl.ROAD[1:]):
        m = next(w[3] for w in isl.WAYS if w[:2] == (a, b) and w[2] == "road")
        pts = road_path(a, b)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=COLOURS[m], lw=5, solid_capstyle="round", zorder=3)
    for a, b, kind, moments, one_way, needs in isl.WAYS:
        if kind != "road":
            pa, pb = xyz(a), xyz(b)
            ax.annotate("", xy=pb[:2], xytext=pa[:2], zorder=4, arrowprops=dict(arrowstyle="-|>" if one_way else "-", color=COLOURS[moments], lw=2.4,
                                                                               ls=":" if needs else "--", shrinkA=5, shrinkB=5))
    for r, (p, shows, _t) in isl.REVEALS.items():
        e = eye_at(p)
        for t in shows:
            th = isl.THINGS[t]
            ok = sight(e, th)
            ax.plot([e[0], th[0]], [e[1], th[1]], color="#1f6e5c" if ok else "#c0392b", lw=1, ls="-" if ok else "--", alpha=0.7, zorder=2)
    for p in isl.PLACES:
        x, z, _y = xyz(p)
        ax.plot(x, z, "s" if p in isl.HERO else "o", color="#3a3128", ms=9 if p in isl.HERO else 6, zorder=5)
        ax.text(x + 2, z + 1.5, p, fontsize=10, weight="bold", zorder=6)
    for r, (p, _s, _t) in isl.REVEALS.items():
        x, z, _y = xyz(p)
        ax.text(x - 2, z - 5, "R" + r, fontsize=10, color="#1f6e5c", weight="bold", zorder=6)
    for q, (p, _m, _h) in isl.ACTS.items():
        x, z, _y = xyz(p)
        ax.text(x - 7, z + 3, q, fontsize=9, color="white", weight="bold", zorder=7, bbox=dict(boxstyle="round", fc="#b8261c", ec="none"))
    for t in ("wreck", "heap", "lighthouse"):
        x, z, _y = isl.THINGS[t]
        ax.plot(x, z, "*", color="#222", ms=12, zorder=6)
        ax.text(x + 2, z - 6, t, fontsize=8, zorder=6)
    for m, label in (("AB", "both moments"), ("A", "A only (the evening)"), ("B", "B only (the present)")):
        ax.plot([], [], color=COLOURS[m], lw=4, label=label)
    ax.plot([], [], color="#5a5148", lw=2, ls="--", label="stair or short way")
    ax.plot([], [], color="#5a5148", lw=2, ls=":", label="opened by an act or the lantern")
    ax.plot([], [], color="#1f6e5c", lw=1, label="a reveal sees it")
    ax.plot([], [], color="#c0392b", lw=1, ls="--", label="the rock hides it (a finding)")
    ax.legend(loc="lower right", fontsize=9, title="thick: the spiral road   square: hero building   red: act", title_fontsize=9)
    ax.set_xlim(-130, 130)
    ax.set_ylim(-110, 105)
    ax.set_title("the island on paper (drawn from tools/map/island_spec.py): x east, z north, metres; contours every 2 m", fontsize=13, weight="bold")
    path = os.path.join(out, "island_paper.png")
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def draw_harbour(out):
    """Slice a in plan, A above B: the quay, the heap, the gate and the wreck, the office, the pier, the slipway and the crate (8.1, 8.2)."""
    from matplotlib.patches import Rectangle
    plt, fig, _ax = _figure((1, 1))
    plt.close(fig)
    fig, axes = plt.subplots(2, 1, figsize=(15, 13), dpi=100)
    fig.patch.set_facecolor("#f4ecdf")
    x0, x1, z0, z1 = isl.QUAY
    ix0, ix1, iz0, iz1 = isl.INNER
    ox0, ox1, oz0, oz1 = isl.OFFICE
    sx0, sx1, sz0, sz1 = isl.SLIPWAY
    px0, px1, pz = isl.PIER

    def label(ax, x, y, t, **k):
        ax.text(x, y, t, fontsize=k.pop("fontsize", 9), bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85), zorder=9, **k)

    for ax, m in zip(axes, "AB"):
        ax.set_facecolor("#8fb3cf" if m == "A" else "#56709a")
        ax.set_aspect("equal")
        ax.add_patch(Rectangle((ix0 - 4, z1), x1 - ix0 + 14, 16, color="#cdbb94"))
        ax.add_patch(Rectangle((ix1, z0), x1 - ix1, z1 - z0, color="#e3d6b8"))
        ax.add_patch(Rectangle((ix0 - 4, iz1), 4, 4, color="#cdbb94"))
        ax.add_patch(Rectangle((ix0 - 4, iz0), 4, iz1 - iz0, color="#cdbb94"))
        ax.add_patch(Rectangle((ix0, iz1), ix1 - ix0, z1 + 16 - iz1, color="#cdbb94"))
        label(ax, ix0 + 1, iz1 - 4, "inner harbour")
        ax.plot([ix0, ix1], [iz0, iz0], color="#2b2118", lw=7 if m == "A" else 3, ls="-" if m == "A" else (0, (2, 1)), zorder=5)
        ax.add_patch(Rectangle((isl.GATE_X, z1 - 4), 4, 4, color="#a8977f", ec="#3a3128"))
        label(ax, isl.GATE_X + 4.5, z1 - 3, "H2 lock keeper's hut and the gate: " + ("shut for the night;\nthe lock keeper on the quay (Q1)" if m == "A" else "rusted shut (open after Q1);\nthe diary in the hut"))
        if m == "B":
            ax.add_patch(Rectangle((isl.HEAP[0], z0), isl.HEAP[1] - isl.HEAP[0], z1 - z0, color="#6e5b47", zorder=4))
            label(ax, isl.HEAP[0] - 2, z0 - 4, "T1 heap of wreck, %.1f m" % isl.HEAP_HEIGHT)
            ax.plot(*isl.WRECK, marker="|", ms=30, mew=4, color="#1c1410", zorder=6)
            label(ax, isl.WRECK[0] + 2, isl.WRECK[1] - 1, "the mast of the Alba (T0)")
        else:
            for i in range(4):
                ax.add_patch(Rectangle((-36 + i * 6, z1 - 3), 4, 2, color="#d9861c"))
            label(ax, -36, z1 - 6.5, "stalls of the fair")
            label(ax, -60, -26, "the fleet is out: no boats in the harbour")
        ax.plot(*isl.START_AT, "o", color="#b8261c", ms=11, zorder=7)
        ax.annotate("", xy=(isl.START_AT[0] - 5, isl.START_AT[1] + 5), xytext=isl.START_AT, arrowprops=dict(arrowstyle="-|>", color="#b8261c", lw=2), zorder=7)
        label(ax, isl.START_AT[0] - 1, isl.START_AT[1] - 3.6, "H1 start (B): faces NW", fontsize=8)
        ax.add_patch(Rectangle((isl.SEA_STAIR_X - 1.5, z1), 3, 12, color="#a8977f"))
        label(ax, isl.SEA_STAIR_X + 2, z1 + 8, "sea stair up to M1 (reveal 1)", fontsize=8)
        ax.add_patch(Rectangle((ox0, oz0), ox1 - ox0, oz1 - oz0, color="#f3e6cc", ec="#3a3128", lw=2, zorder=5))
        label(ax, ox0 - 1, oz1 + 1.5, "H3 office: " + ("the crew list on the desk" if m == "A" else "a beam across the door; the copy upstairs"), fontsize=8)
        end = pz if m == "A" else pz + isl.PIER_GAP
        ax.add_patch(Rectangle((px0, end), px1 - px0, oz0 - end, color="#a8977f", zorder=4))
        if m == "B":
            ax.add_patch(Rectangle((px0 - 1, pz), px1 - px0 + 2, isl.PIER_GAP, fill=False, ec="#f0b44c", ls="--", lw=2, zorder=5))
            label(ax, px1 + 2, pz + 1, "T3 gone %.1f m: the lantern set down in A holds it" % isl.PIER_GAP, fontsize=8)
        label(ax, px1 + 2, pz - 3, "H4 last bollard" + (": the carving (Q1)" if m == "B" else ""), fontsize=8)
        ax.add_patch(Rectangle((sx0, sz0), sx1 - sx0, sz1 - sz0, color="#bfae8c", ec="#7d6c58", zorder=3))
        label(ax, sx1 + 1, sz1 - 1, "H5 slipway", fontsize=9)
        if m == "A":
            ax.add_patch(Rectangle((sx0 + 2.5, sz1 - 1.6), 1.2, 1.2, color="#8a5a2b", zorder=6))
            ax.annotate("", xy=(sx0 + 1.2, isl.SHALLOWS_Z), xytext=(sx0 + 3.1, sz1 - 1.8), arrowprops=dict(arrowstyle="-|>", color="#b8261c", lw=2.5), zorder=6)
            label(ax, sx1 + 1, isl.SHALLOWS_Z - 1, "T2 push the ballast crate\ninto the shallows", fontsize=8)
        else:
            ax.add_patch(Rectangle((sx0 + 0.4, isl.SHALLOWS_Z - 0.7), 1.4, 1.4, color="#9a948a", ec="#3a3128", zorder=6))
            label(ax, sx1 + 1, isl.SHALLOWS_Z - 2, "its stone, %.1f m: a step to the\nupper door of the office, %.1f m" % (isl.CRATE_STONE, isl.OFFICE_DOOR), fontsize=8)
        ax.annotate("", xy=(x1 + 8, z1 + 10), xytext=(isl.WAREHOUSE_LANE[0], z1 + 0.5), arrowprops=dict(arrowstyle="-|>", color="#3a3128", lw=4))
        label(ax, isl.WAREHOUSE_LANE[0] - 2, z1 + 11, "H6 the road climbs east", fontsize=8)
        ax.set_xlim(ix0 - 4, x1 + 10)
        ax.set_ylim(pz - 8, z1 + 16)
        ax.set_title("%s   slice a, the harbour in plan (metres, north up)" % ("A  the evening" if m == "A" else "B  twelve years on"), fontsize=12, weight="bold")
    path = os.path.join(out, "island_harbour.png")
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def run(out=None, pictures=True):
    check = check_island()
    jump, gap, found = body_jump()
    total = sum(path_length(road_path(a, b)) for a, b in zip(isl.ROAD, isl.ROAD[1:]))
    for f in check.failed:
        print("  FAIL (island):", f)
    for f in check.found:
        print("  FINDING (for the author):", f)
    for k, v in isl.READINGS.items():
        print("  READING (for the author): %s: %s" % (k, v))
    print("island: %d places, %d ways, %d clues, spiral %.0f m; %d checks, %d failed, %d findings; jump %.1f m, furthest gap %.1f m (%s)" % (
        len(isl.PLACES), len(isl.WAYS), len(isl.CLUES), total, check.total, len(check.failed), len(check.found), jump, gap,
        "config/default.ini" if found else "the built-in values"))
    if pictures:
        out = out or os.path.join(REPO, "docs", "images", "island")
        os.makedirs(out, exist_ok=True)
        for p in (draw_island(out), draw_harbour(out)):
            print(os.path.relpath(p, REPO))
    return 1 if check.failed else 0
