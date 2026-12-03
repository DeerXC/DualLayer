"""town_paper.py - the compact town on paper: the checks of town_spec.py and its two pictures (docs/DESIGN.md 7, 8 and 12, step 2).

    python tools/dlmap.py spec            the checks and docs/images/map/compact_plan.png, compact_section.png

The checks hold the data to the design: the obstacle rule (principle 6), the two hard gates and the free lower town (7.4), a route from the
start to the beacon that never needs an optional puzzle, no state from which the beacon is lost, the loops, the dead ends and their gifts,
the reveals over the ground, the heights against the jump of config/default.ini, and that nothing leads out of the town.
"""
import collections
import configparser
import math
import os

import town_spec as ts
from checks import Report

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BODY_REACH = 0.75             # metres the body adds to a jump's flight across a gap (its width at take-off and landing)
STEP_MAIN = 1.2               # the highest step of the main path (DESIGN 11)


# ------------------------------------------------------------------------------------------------------------------------------- the jump
def _feel():
    """The jump of config/default.ini [player] (the built-in values when it is not there): height, the furthest gap and where it was read."""
    v = {"jump_height": 1.5, "gravity": 27.5, "fall_gravity_scale": 1.25, "air_speed_max": 4.6}
    cfg = configparser.ConfigParser(inline_comment_prefixes=("#",))
    path = os.path.join(REPO, "config", "default.ini")
    found = bool(cfg.read(path, encoding="utf-8")) and cfg.has_section("player")
    if found:
        for k in v:
            if cfg.has_option("player", k):
                v[k] = cfg.getfloat("player", k)
    h, g = v["jump_height"], v["gravity"]
    flight = math.sqrt(2 * h / g) + math.sqrt(2 * h / (g * v["fall_gravity_scale"]))
    return h, v["air_speed_max"] * flight + BODY_REACH, found


# ------------------------------------------------------------------------------------------------------------------------------- the walk
def _key(a, b):
    return "%s-%s" % (a, b)


def _steps(place, moment, solved, without=()):
    """The places one way leads to from `place` in `moment`, with the puzzles in `solved` done."""
    out = []
    for a, b, moments, one_way, _kind, puzzle in ts.WAYS:
        if moment not in moments or (puzzle is not None and (puzzle not in solved or puzzle in without)):
            continue
        if a == place:
            out.append(b)
        elif b == place and not one_way:
            out.append(a)
    return out


def _may_be(place, moment, solved):
    refused = ts.REFUSED.get(place)
    return refused is None or refused[0] != moment or (refused[1] is not None and refused[1] in solved)


def _explore(without=(), closed=None):
    """Every state (place, moment, puzzles done) the player can reach, and the edges between them."""
    first = (ts.START, "B", frozenset())
    seen, todo, edges = {first}, [first], collections.defaultdict(set)
    while todo:
        place, moment, solved = todo.pop()
        nxt = []
        for p, (act_at, _act, _seen_at, act_moment) in ts.PUZZLES.items():
            if act_at == place and act_moment == moment and p not in solved and p not in without:
                nxt.append((place, moment, solved | {p}))
        other = "A" if moment == "B" else "B"
        if _may_be(place, other, solved):
            nxt.append((place, other, solved))
        nxt += [(q, moment, solved) for q in _steps(place, moment, solved, without) if _may_be(q, moment, solved) and q != closed]
        for s in nxt:
            edges[(place, moment, solved)].add(s)
            if s not in seen:
                seen.add(s)
                todo.append(s)
    return seen, edges


def _done(state):
    return ts.PUZZLES and max(ts.PUZZLES) in state[2]


def _tier(place):
    t = ts.PLACES[place][1]
    return {"wall": 1, "gorge": 2}.get(t, t)


# ------------------------------------------------------------------------------------------------------------------------------- the checks
def check_spec():
    check = Report()
    P, names = ts.PLACES, set(ts.PLACES)
    jump, gap, _ = _feel()

    # the data is whole
    for a, b, moments, _o, _k, puzzle in ts.WAYS:
        check(a in names and b in names, "way %s: a place that is not in PLACES" % _key(a, b))
        check(moments in ("A", "B", "AB"), "way %s: moments are A, B or AB" % _key(a, b))
        check(puzzle is None or puzzle in ts.PUZZLES, "way %s: no puzzle %s" % (_key(a, b), puzzle))
    for p, (at, act, seen_at, moment) in ts.PUZZLES.items():
        check(at in names and seen_at in names and act in ts.ACTS and moment in "AB", "puzzle %d: a place, act or moment that does not exist" % p)
        (_n, _t, x0, z0, _y0), (_m, _u, x1, z1, _y1) = P[at], P[seen_at]
        check(math.hypot(x1 - x0, z1 - z0) <= ts.NEAR, "puzzle %d: the act and what it does are more than %.0f m apart (principle 7)" % (p, ts.NEAR))
    check(set(a for _p, (_at, a, _s, _m) in ts.PUZZLES.items()) == set(ts.ACTS), "every act of the language is asked once at least (8.1)")

    # every place stands where its tier is
    for k, (_n, tier, x, z, y) in P.items():
        if tier == "gorge":
            x0, z0, x1, z1 = ts.GORGE_BOX
            check(x0 <= x <= x1 and z0 <= z <= z1, "%s is in the gorge" % k)
        elif tier == "wall":
            check(abs(x - ts.WALL_BOX[2]) <= 1.5 and ts.WALL_BOX[1] <= z <= ts.WALL_BOX[3], "%s stands on the east wall" % k)
        else:
            _tn, h, x0, z0, x1, z1 = ts.TIERS[tier]
            check(x0 - 3 <= x <= x1 + 3 and z0 - 3 <= z <= z1 + 3, "%s stands in tier %d" % (k, tier))
            check(y >= h - 6, "%s is not far below the street of its tier" % k)
    for t, (_n, _h, x0, z0, x1, z1) in ts.TIERS.items():
        box = ts.HARBOUR_BOX if t == 0 else ts.WALL_BOX
        check(box[0] <= x0 and box[1] <= z0 and x1 <= box[2] and z1 <= box[3], "tier %d lies inside %s" % (t, "the harbour" if t == 0 else "the wall"))
    check(ts.HARBOUR_BOX[3] <= ts.WALL_BOX[1] and ts.GORGE_BOX[0] > ts.WALL_BOX[2], "the harbour is south of the wall and the gorge east of it")

    # principle 6: the past is shut by people, the present by time
    obstacle = collections.defaultdict(dict)
    for where, moment, cause, _why in ts.OBSTACLES:
        check((moment, cause) in (("A", "people"), ("B", "time")), "%s in %s is shut by %s (principle 6: A by people, B by time)" % (where, moment, cause))
        obstacle[where][moment] = cause
    for a, b, moments, _o, _k, puzzle in ts.WAYS:
        twin = any(c == a and d == b and m != moments for c, d, m, _o2, _k2, _p2 in ts.WAYS)        # the same way, in the other moment
        if moments != "AB" and not twin:
            other = "B" if moments == "A" else "A"
            check(other in obstacle[_key(a, b)], "way %s of %s only: no obstacle says why it is shut in %s" % (_key(a, b), moments, other))
        if puzzle is not None:
            check(moments in obstacle[_key(a, b)], "way %s opened by puzzle %d: no obstacle in %s before it" % (_key(a, b), puzzle, moments))

    # the route: hard gates, a free lower town, no lost state
    seen, edges = _explore()
    places = {s[0] for s in seen}
    check(places == names, "every place is reached: missing %s" % ", ".join(sorted(names - places)))
    check(any(_done(s) for s in seen), "the beacon can be lit from the start")
    for gate in ts.HARD_GATES:
        at = ts.PUZZLES[gate][0]
        past = {st[0] for st in _explore(closed=at)[0]}
        if gate == ts.HARD_GATES[0]:
            leak = sorted(p for p in past if _tier(p) != 0)              # nothing above the harbour
        else:
            leak = sorted(p for p in past if p == ts.GOAL)               # no beacon
        check(not leak, "puzzle %d is a hard gate: without %s nothing leads to %s" % (gate, at, ", ".join(leak)))
    top = {s[0] for s in seen if _tier(s[0]) == 3}
    early = {s[0] for s in seen if _tier(s[0]) == 3 and 4 not in s[2]}
    check(top and not early, "the upper tier is reached only by the way the cistern opens (puzzle 4): %s" % ", ".join(sorted(early)))
    free, _ = _explore(without=ts.OPTIONAL)
    check(any(_done(s) for s in free), "the beacon is lit without the optional puzzles %s" % (ts.OPTIONAL,))
    behind = {p for p in names if all(s[2] - {ts.HARD_GATES[0]} for s in seen if s[0] == p)}       # first reached through an act
    lower = {p for p, v in P.items() if v[1] in (1, 2, "wall")} - behind
    reached_lower = {s[0] for s in seen if s[2] == frozenset({ts.HARD_GATES[0]})}
    check(lower <= reached_lower, "the lower town is free once the sea gate is passed, with no other puzzle: %s" % ", ".join(sorted(lower - reached_lower)))
    win = {s for s in seen if _done(s)}
    back = collections.defaultdict(set)
    for s, ts_ in edges.items():
        for t in ts_:
            back[t].add(s)
    alive, todo = set(win), list(win)
    while todo:
        s = todo.pop()
        for r in back[s]:
            if r not in alive:
                alive.add(r)
                todo.append(r)
    lost = sorted({"%s in %s" % (s[0], s[1]) for s in seen - alive})
    check(not lost, "no state loses the beacon (a one-way way or a refused switch): %s" % ", ".join(lost[:6]))

    # loops, dead ends, reveals
    adj = collections.defaultdict(set)
    for a, b, moments, one_way, _k, _p in ts.WAYS:
        adj[a].add((b, moments))
        if not one_way:
            adj[b].add((a, moments))
    for name, (ring, _what) in ts.LOOPS.items():
        check(ring[0] == ring[-1] and len(ring) >= 4, "loop %s closes on itself" % name)
        check(all(any(n == q for n, _m in adj[p]) for p, q in zip(ring, ring[1:])), "loop %s: every step is a way, walked in its direction" % name)
        moved = any(m != "AB" for p in ring for _n, m in adj[p])
        check(moved, "loop %s: a way of one moment is on it or leaves it (7.4)" % name)
    for p in names:
        degree = len({n for n, _m in adj[p]} | {a for a, b, *_ in ts.WAYS if b == p})
        if degree == 1 and p not in (ts.GOAL, ts.START):
            check(p in ts.DEAD_ENDS, "%s is a dead end and gives nothing (7.7)" % p)
    for p in ts.DEAD_ENDS:
        check(p in names, "dead end %s is a place" % p)
    for r, (eye, sees, tight) in ts.REVEALS.items():
        check(len(sees) >= 2 and all(s in ts.LANDMARKS for s in sees), "%s shows two landmarks at least" % r)
        check(tight is None or any(n == tight for n, _m in adj[eye]), "%s comes after a tight place next to it" % r)
        for s in sees:
            check(_seen(eye, s), "%s: the ground hides %s from the eye" % (r, ts.LANDMARKS[s][0]))
    for eye in ("quay", "terrace", "citadel", "gorge_floor"):
        check(_seen(eye, "tower"), "the tower is seen from %s (7.7)" % eye)

    # heights against the body
    check(ts.RAMP_WALL > jump + 0.3, "the fallen ramp (%.1f m) is not jumped (%.1f m)" % (ts.RAMP_WALL, jump))
    check(ts.CRATE_HEAP <= STEP_MAIN and ts.RAMP_WALL - ts.CRATE_HEAP <= STEP_MAIN, "the heap of the crate makes two steps of the main path")
    check(ts.WALL_BREAK_GAP > gap + 0.5, "the break of the wall walk (%.1f m) is wider than the furthest jump (%.1f m)" % (ts.WALL_BREAK_GAP, gap))
    check(ts.WALL_OVER_INSIDE >= 2 * jump and ts.WALL_OVER_OUTSIDE >= 15, "the wall cannot be climbed out of (7.4)")
    check(ts.TOWER_TOP > ts.TIERS[3][1] + 20, "the tower stands well over the citadel")

    # the direction: the sea south, the town climbing north, the gorge east, the tower north of the start
    heights = [ts.TIERS[t] for t in sorted(ts.TIERS)]
    check(all(a[1] < b[1] and a[3] < b[3] for a, b in zip(heights, heights[1:])), "each tier is higher and further north than the one below it")
    check(ts.TIERS[0][1] - ts.SEA_Y >= ts.QUAY_OVER_SEA and ts.HARBOUR_BOX[1] > ts.SEA_Y - 10, "the quay stands over the sea")
    check(all(v[2] > ts.WALL_BOX[2] for v in ts.PLACES.values() if v[1] == "gorge"), "the gorge is east of the town")
    sx, sz = ts.PLACES[ts.START][2], ts.PLACES[ts.START][3]
    tx, tz = ts.LANDMARKS["tower"][1], ts.LANDMARKS["tower"][2]
    check(abs(math.degrees(math.atan2(tx - sx, tz - sz))) < 45, "from the start the tower lies within 45 degrees of north")
    return check


def _ground(x, z):
    """The height of the ground of the plan at (x, z): the highest tier whose box holds it (houses not counted: they are judged in clay)."""
    h = 0.0
    for _n, y, x0, z0, x1, z1 in ts.TIERS.values():
        if x0 <= x <= x1 and z0 <= z <= z1:
            h = max(h, y)
    return h


def _seen(eye, landmark):
    """True when a line from the eye at `eye` to the top of `landmark` passes over the ground of the plan."""
    _n, tier, x0, z0, y0 = ts.PLACES[eye]
    _m, x1, z1, y1 = ts.LANDMARKS[landmark]
    y0 += ts.EYE
    for i in range(1, 40):
        f = i / 40.0
        x, z, y = x0 + (x1 - x0) * f, z0 + (z1 - z0) * f, y0 + (y1 - y0) * f
        own = tier in ts.TIERS and _ground(x, z) == ts.TIERS[tier][1]
        if not own and math.hypot(x - x1, z - z1) > 4 and _ground(x, z) > y + 0.5:
            return False
    return True


# ------------------------------------------------------------------------------------------------------------------------------- the pictures
COLOURS = {"AB": "#5a5148", "A": "#d9861c", "B": "#3b45a8"}


def draw_compact(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    os.makedirs(out, exist_ok=True)
    done = []
    for kind in ("plan", "section"):
        fig, ax = plt.subplots(figsize=(15, 12) if kind == "plan" else (16, 9), dpi=100)
        fig.patch.set_facecolor("#f4ecdf")
        ax.set_facecolor("#f4ecdf")
        if kind == "plan":
            ax.set_aspect("equal")
            ax.add_patch(Rectangle((-60, -14), 130, 16, color="#7fa7c9"))
            x0, z0, x1, z1 = ts.GORGE_BOX
            ax.add_patch(Rectangle((x0, z0 - 16), x1 - x0, z1 - z0 + 16, color="#a9bfd1"))
            x0, z0, x1, z1 = ts.WALL_BOX
            ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fill=False, ec="#7d6c58", lw=6))
            for t, (n, h, x0, z0, x1, z1) in ts.TIERS.items():
                ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, color="#d8c8ac", alpha=0.35 + 0.15 * t))
                ax.text(x0 + 1, z1 - 2.5, "tier %d  %s  %.0f m" % (t, n, h), fontsize=10, weight="bold")
            pos = {k: (v[2], v[3]) for k, v in ts.PLACES.items()}
        else:
            ax.add_patch(Rectangle((-16, ts.SEA_Y - 4), 16 + ts.HARBOUR_BOX[1], 4, color="#7fa7c9"))
            for t, (n, h, _x0, z0, _x1, z1) in ts.TIERS.items():
                top = max(v[4] for v in ts.PLACES.values() if v[1] == t)          # the market street climbs to the east fork
                ax.plot([z0, z1], [h, top if t == 1 else h], color="#3a3128", lw=4)
                ax.text(z0, h + 0.8, "tier %d  %s" % (t, n), fontsize=10, weight="bold")
            tz, ty = ts.LANDMARKS["tower"][2], ts.TIERS[3][1]
            ax.add_patch(Rectangle((tz - 2.5, ty), 5, ts.TOWER_TOP - ty, color="#a8977f"))
            pos = {k: (v[3], v[4]) for k, v in ts.PLACES.items()}
        for a, b, moments, one_way, _k, puzzle in ts.WAYS:
            (xa, ya), (xb, yb) = pos[a], pos[b]
            ax.annotate("", xy=(xb, yb), xytext=(xa, ya), arrowprops=dict(arrowstyle="-|>" if one_way else "-", color=COLOURS[moments], lw=3,
                                                                           ls="--" if one_way else "-", shrinkA=4, shrinkB=4))
        for k, (x, y) in pos.items():
            ax.plot(x, y, "o", color="#3a3128", ms=5)
            ax.text(x + 0.8, y + 0.6, k, fontsize=8)
        for p, (at, act, _s, moment) in ts.PUZZLES.items():
            x, y = pos[at]
            ax.text(x - 2.2, y - 2.6, str(p), color="white", fontsize=10, weight="bold", ha="center", va="center",
                    bbox=dict(boxstyle="circle", fc="#b8261c", ec="none"))
        for r, (eye, _s, _t) in ts.REVEALS.items():
            x, y = pos[eye]
            ax.text(x + 0.8, y - 2.0, r, color="#1f6e5c", fontsize=10, weight="bold")
        for k in ts.DEAD_ENDS:
            x, y = pos[k]
            ax.text(x - 1.6, y + 0.6, "*", color="#8a5a00", fontsize=16, weight="bold")
        for m, label in ((("AB", "both moments"), ("A", "A only (the evening)"), ("B", "B only (the present)"))):
            ax.plot([], [], color=COLOURS[m], lw=3, label=label)
        ax.plot([], [], color="#5a5148", lw=3, ls="--", label="one way")
        ax.legend(loc="upper right" if kind == "plan" else "upper left", fontsize=9, title="red: puzzle   green: reveal   *: dead end", title_fontsize=9)
        ax.set_title("the compact town, %s (drawn from tools/map/town_spec.py)" % ("in plan, metres" if kind == "plan" else "in section, south (the sea) to north, height in metres; the gorge east of the town is folded in"),
                     fontsize=13, weight="bold")
        ax.grid(alpha=0.2)
        path = os.path.join(out, "compact_%s.png" % kind)
        fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        done.append(path)
    return done


def run(out=None, pictures=True):
    check = check_spec()
    jump, gap, found = _feel()
    for f in check.failed:
        print("  FAIL (compact):", f)
    print("compact town: %d places, %d ways, %d obstacles, %d puzzles, %d loops; %d checks, %d failed; jump %.1f m, furthest gap %.1f m (%s)" % (
        len(ts.PLACES), len(ts.WAYS), len(ts.OBSTACLES), len(ts.PUZZLES), len(ts.LOOPS), check.total, len(check.failed), jump, gap,
        "config/default.ini" if found else "the built-in values"))
    if pictures:
        for p in draw_compact(out or os.path.join(REPO, "docs", "images", "map")):
            print(os.path.relpath(p, REPO))
    return 1 if check.failed else 0
