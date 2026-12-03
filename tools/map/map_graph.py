"""map_graph.py - the structure of the whole map as data (docs/DESIGN.md 7.14 and 7.15): the places, the ways between them, the loops that the player can feel, the things
that a dead end gives, and what the two moments change in each loop. The checks of the plan (`check_plan`) and the pictures (`town_map.py`, `town_view.py`) are made from this
file, so a change of the plan is a change of a line here.

A node is a place of the plan: (name, district, x, z, y, kind). x is east, z is north, y is up (metres; the positions are the plan's and are found in the clay studies).
An edge is (a, b, kind, moments, one_way): kind is walk, stair, lift, wall (the wall walk), roof (a link between roofs), gate (a way that a puzzle opens), link (a way that
opens when a way is finished), drop (one way, down), bonly and aonly (a way that only the present or only the past has), arcade (a way through a building:
the hall of arches, the foot of the clock tower); moments is "AB", "A" or "B".

    python tools/dlmap.py plan                        the numbers of the plan and its checks (about a second); exit code 1 when a check fails
"""
import collections
import heapq
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checks import Report  # noqa: E402

DISTRICTS = {"SF": "sea front", "W": "west", "E": "east", "N": "north", "R": "the Rock"}

# id: (name, district, x, z, y, kind)    kind: start gate puzzle hub room view lure keeper roof secret link goal node
NODES = {
    "q": ("quay (start)", "SF", 8, -70, -6, "start"),
    "sg": ("sea gate", "SF", 0, -62, -4.5, "gate"),
    "t6": ("air-step lane", "SF", 0, -54, -3, "puzzle"),
    "j0": ("fork", "SF", 0, -46, -3, "node"),
    "cu": ("customs yard", "SF", 18, -52, -3, "room"),
    "cl": ("cooper lane", "SF", 15, -45, -1, "room"),
    "fm": ("fish market square", "SF", 0, -37, 0, "hub"),
    "lp": ("lamplighter court", "SF", 30, -39, 0, "room"),
    "ov": ("rim lookout", "SF", -12, -25, 3, "view"),
    "gW": ("west exit (the gate of the west)", "SF", -28, -35, 0, "gate"),
    "gE": ("east exit (the fork)", "SF", 48, -33, 3, "node"),
    "wf": ("foot of the market stairs", "W", -50, -35, 0, "node"),
    "ms": ("landing of the market stairs (the first look back over the harbour)", "W", -54, -12, 3, "view"),
    "wp": ("market plaza", "W", -59, 11, 6, "hub"),
    "ww": ("weaver lane chapel", "W", -72, 3, 6, "room"),
    "ct": ("clock tower", "W", -52, 17, 9, "lure"),
    "wg": ("garden lane", "W", -62, 24, 10, "node"),
    "gt": ("garden terrace", "W", -51, 32, 14, "puzzle"),
    "wl": ("great well", "W", -50, 3, 6, "secret"),
    "ci": ("cistern", "W", -38, -6, 1, "secret"),
    "sc": ("market hall scaffold", "W", -41, 12, 11, "puzzle"),
    "r1": ("roof island 1", "W", -57, 21, 13, "roof"),
    "r2": ("roof island 2", "W", -45, 14, 15, "roof"),
    "wb": ("west bastion (warden)", "W", -27, 6, 13.7, "keeper"),
    "br": ("west bridge", "W", -19, 2, 13.7, "link"),
    "gfw": ("gorge floor (B)", "W", -19, -8, 2, "secret"),
    "lf": ("lift", "R", -5.5, -16, 2, "puzzle"),
    "w0": ("start of the wall walk", "N", 56, -44, 4.5, "gate"),
    "wa": ("wall tower 1", "N", 88, -22, 16, "view"),
    "wb2": ("wall tower 2", "N", 96, 12, 24, "view"),
    "wc": ("wall tower 3", "N", 88, 38, 35, "view"),
    "wd": ("north tower", "N", 62, 58, 40, "view"),
    "ws": ("stair down", "N", 56, 50, 30, "node"),
    "uh": ("upper street", "N", 34, 52, 28, "hub"),
    "th": ("theatre", "N", 22, 40, 26, "view"),
    "tn": ("tanner lane", "N", 44, 42, 26, "room"),
    "ch": ("tannery chimney", "N", 40, 38, 26, "lure"),
    "gh": ("gatehouse", "N", 19, 55, 29, "puzzle"),
    "ghT": ("gatehouse tower", "N", 30, 64, 34, "view"),
    "nw": ("north wall section", "N", 46, 63, 37, "node"),
    "wln": ("wall lane", "N", -20, 56, 30, "node"),
    "wle": ("west end of the wall lane", "N", -53, 48, 24, "node"),
    "cs": ("cliff stair", "N", 8, 68, 36, "node"),
    "wpo": ("watch post (keeper)", "N", 6, 79, 42, "keeper"),
    "nb": ("night bell tower", "N", 14, 86, 44, "goal"),
    "ef": ("east flank lane and canal", "E", 46, -24, 3, "puzzle"),
    "l1": ("first lock", "E", 40, -14, 3, "hub"),
    "l2": ("second lock", "E", 48, -4, 8, "node"),
    "l3": ("third lock (the barge)", "E", 58, 6, 13, "puzzle"),
    "l4": ("fourth lock", "E", 68, 16, 17, "node"),
    "wt": ("water tower (lockmaster)", "E", 84, 26, 21, "keeper"),
    "ml": ("mill lane plank", "E", 68, -3, 14, "puzzle"),
    "mr": ("mill roof island", "E", 74, 13, 19, "roof"),
    "aq": ("aqueduct catwalk (A)", "E", 92, 31, 37, "secret"),
    "es": ("east stair", "E", 33, -4, 10, "node"),
    "eb": ("east bridge", "E", 27, 0, 14, "link"),
    "rp": ("Rock plaza", "R", 0, -4, 14, "hub"),
    "chR": ("church", "R", 0, 1, 14, "node"),
    "cg": ("church gallery", "R", 0, 1, 25, "secret"),
    "tw": ("tower door", "R", 0, 8.5, 14, "gate"),
    "tt": ("belfry", "R", 0, 8.5, 40, "goal"),
    "cw": ("cliff way", "N", 3, 30, 22, "link"),
    # the land gate in the north-west wall: the road that the traveller came by long after the storm; shut in A (the bridge drawn up), fallen in B (the bridge in the ditch)
    "lg": ("land gate", "N", -60, 44.5, 24, "room"),
    # the quay (a closed harbour: the only place outside the wall that the player may go to; four places off the quay, each with a reward)
    "dg": ("customs house", "SF", 18, -74, -6, "room"),
    "pr": ("end of the pier", "SF", -24, -104, -6.5, "view"),
    "by": ("boatyard", "SF", 34, -70, -6, "room"),
    "mo": ("mole beacon", "SF", 14, -128, -3.9, "view"),
    # the lower town: a tavern on the way west, so that the fork behind the lane has three ways
    "tv": ("lantern tavern", "SF", -14, -47, -3, "room"),
    # the west: the market hall, a hall of arches that is a way through
    "mh": ("market hall", "W", -36, 18, 11, "room"),
}

EDGES = [
    ("q", "sg", "walk", "AB", 0), ("sg", "t6", "gate", "AB", 0), ("t6", "j0", "walk", "AB", 0), ("j0", "fm", "walk", "AB", 0), ("j0", "cu", "walk", "AB", 0),
    ("cu", "cl", "gate", "AB", 0), ("cl", "fm", "walk", "AB", 0), ("fm", "lp", "walk", "AB", 0), ("lp", "cl", "walk", "AB", 0), ("fm", "ov", "stair", "AB", 0),
    ("fm", "gW", "walk", "AB", 0), ("gW", "wf", "walk", "AB", 0), ("lp", "gE", "walk", "AB", 0),
    ("gE", "ef", "walk", "AB", 0), ("gE", "w0", "stair", "AB", 0),
    ("wf", "ms", "stair", "AB", 0), ("ms", "wp", "stair", "AB", 0), ("wp", "ww", "walk", "AB", 0), ("wp", "ct", "walk", "AB", 0), ("ct", "r1", "stair", "AB", 0), ("wp", "wg", "walk", "AB", 0),
    ("wg", "gt", "walk", "AB", 0), ("wg", "r1", "stair", "AB", 0), ("r1", "r2", "roof", "AB", 0), ("r2", "sc", "roof", "AB", 0), ("sc", "wp", "stair", "AB", 0),
    ("wp", "wl", "walk", "AB", 0), ("wl", "ci", "bonly", "B", 0), ("ci", "gfw", "bonly", "B", 0), ("gfw", "br", "bonly", "B", 0), ("sc", "wb", "gate", "AB", 0),
    ("wb", "br", "gate", "AB", 0), ("wb", "rp", "link", "AB", 0), ("gfw", "lf", "bonly", "B", 0), ("lf", "rp", "lift", "AB", 0),
    ("wle", "gt", "drop", "AB", 1),
    ("wle", "lg", "walk", "AB", 0),
    ("ef", "l1", "gate", "AB", 0), ("l1", "l2", "stair", "AB", 0), ("l2", "l3", "stair", "AB", 0), ("l3", "l4", "gate", "AB", 0), ("l4", "wt", "stair", "AB", 0),
    ("l2", "ml", "walk", "AB", 0), ("ml", "l4", "walk", "AB", 0), ("ml", "mr", "roof", "AB", 0), ("mr", "l3", "drop", "AB", 1),
    ("wt", "aq", "aonly", "A", 0), ("aq", "wc", "drop", "A", 1), ("l1", "es", "stair", "AB", 0), ("es", "eb", "walk", "AB", 0), ("eb", "rp", "link", "AB", 0),
    ("w0", "wa", "wall", "AB", 0), ("wa", "wb2", "wall", "AB", 0), ("wb2", "wc", "wall", "AB", 0), ("wc", "wd", "wall", "AB", 0), ("wd", "ws", "stair", "AB", 0),
    ("ws", "uh", "walk", "AB", 0), ("uh", "th", "walk", "AB", 0), ("uh", "tn", "walk", "AB", 0), ("tn", "ch", "gate", "AB", 0), ("ch", "th", "walk", "AB", 0),
    ("uh", "gh", "gate", "AB", 0), ("gh", "wln", "walk", "AB", 0), ("wln", "wle", "walk", "AB", 0), ("gh", "cs", "walk", "AB", 0), ("cs", "wpo", "stair", "AB", 0),
    ("wpo", "nb", "stair", "AB", 0), ("wd", "nw", "wall", "AB", 0), ("nw", "ghT", "gate", "AB", 0), ("ghT", "gh", "stair", "AB", 0), ("wpo", "cw", "link", "AB", 0),
    ("cw", "rp", "link", "AB", 0),
    # the quay: four places off the quay, each a dead end with a reward (REWARDS)
    ("q", "dg", "walk", "AB", 0), ("q", "pr", "walk", "AB", 0), ("q", "by", "walk", "AB", 0), ("q", "mo", "stair", "AB", 0),
    # lanes between places that stood apart, so that a hill town has more than its streets
    ("j0", "tv", "walk", "AB", 0), ("tv", "gW", "walk", "AB", 0), ("cu", "lp", "walk", "AB", 0), ("ww", "wg", "walk", "AB", 0), ("ml", "wt", "walk", "AB", 0), ("th", "gh", "gate", "AB", 0),
    ("mh", "gt", "walk", "AB", 0),
    # ways through a building: under the clock tower, through the market hall
    ("ct", "wg", "arcade", "AB", 0), ("sc", "mh", "arcade", "AB", 0),
    # the ways home, opened by the keeper's solution (DESIGN 7.4): the west a stair down inside the signal house, the east a ride on the freed barge down the locks, the north a dark passage
    # under the watch post to the garden terrace (puzzle_cards.py holds each to what it saves of the walk back to the fish market)
    ("wb", "gW", "drop", "AB", 1), ("wt", "l1", "drop", "AB", 1), ("wpo", "gt", "drop", "AB", 1),
    ("rp", "chR", "walk", "AB", 0), ("rp", "tw", "gate", "AB", 0), ("chR", "cg", "roof", "A", 0),
    ("tw", "tt", "stair", "AB", 0),
]

# The loops that the player can feel: (name, the places in order, the row of the table of 3.9 that makes the two moments differ in it, and where).
# A loop that both moments have in the same way is a loop of one picture; each has one thing that the moments change, and no row serves more than two loops.
LOOPS = [
    ("L1 lower town", ["j0", "cu", "cl", "fm"], "rust", "cu-cl: the cooper's gate is shut in A (his key); left open in A it stands open in B (iron stays as it was left)"),
    ("L2 west roofs", ["wp", "wg", "r1", "r2", "sc"], "rot", "r1-r2: a raw plank in A, gone in B; in B a heap of fallen tiles is the step"),
    ("L3 west underground", ["wp", "wl", "ci", "gfw", "br", "wb", "sc"], "silt", "wl-ci-gfw-br: the way of B only (the well is water and the gorge a moat in A)"),
    ("L4 east mills", ["l2", "l3", "l4", "ml"], "last", "ml-l4: a tarred plank holds in both, a pale one in A only; the basins are water in A and silt in B"),
    ("L5 tanners", ["uh", "tn", "ch", "th"], "growth", "tn-ch: a wall of 3 m in A; a seed planted in A is a vine of 6 m in B"),
    ("L6 north wall", ["uh", "ws", "wd", "nw", "ghT", "gh"], "fall", "nw-ghT: an iron gate of the wall top is shut in A; in B the top is fallen and a heap passes it (the damage rule)"),
]
BIG_LOOPS = [
    ("B1 round the town", ["fm", "lp", "gE", "w0", "wa", "wb2", "wc", "wd", "ws", "uh", "gh", "wln", "wle", "gt", "wg", "wp", "ms", "wf", "gW"],
     "sea front, the wall walk, the upper town, the wall lane, down (one way) to the garden terrace, the west and back"),
    ("B2 the aqueduct (A)", ["gE", "ef", "l1", "l2", "l3", "l4", "wt", "aq", "wc", "wb2", "wa", "w0"],
     "the east flank lane, the locks, the water tower, the catwalk of the aqueduct (A only) to the wall walk and back to the fork"),
]

# What a dead end gives. A place with one way in that is neither the start nor the goal must give one of: view, story, shortcut, favour.
REWARDS = {
    "ov": ("view", "the mast, the clock tower, the water tower and the tannery chimney from one stair above the square (7.15: the first look)"),
    "ww": ("story", "the weaver and her loom: what she says in A is the cloth that hangs in B"),
    "dg": ("story", "the customs officer: the ledger of the last fair, and what he stamps in A is the mark that the ledger keeps in B"),
    "pr": ("favour", "the sailmaker's boy on the pier: a line to be made fast in A holds a wreck in B"),
    "by": ("story", "the shipwright and the hull on the slip: unfinished in A, the bare frame that the quay's wreck is built on in B"),
    "lg": ("view", "the land road and the pass beyond the ditch: where the traveller came from, and the one place from which the way out of the valley is seen; the gate is shut in A and the bridge lies in the ditch in B"),
    "mo": ("view", "the town from the sea, the lighthouse on its headland and the mast over the town: the best look at what the game asks"),
    "cg": ("view", "the gallery round the church drum, A only: the plaza of the Rock and the door of the tower from above, and the three keepers' posts (the scaffold that reaches it is gone in B)"),
}

# The landmarks and the places that must see them (lures): a design intent that `lure_search.py` proves on the model; the checks here only hold the list.
LANDMARKS = {"mast": (0, 8.5), "clock tower": (-52, 17), "water tower": (84, 26), "tannery chimney": (40, 38), "night bell tower": (14, 86), "theatre": (22, 40), "lighthouse": (86, -104)}
SIGHTS = {"ov": ["mast", "clock tower", "water tower", "tannery chimney"], "wa": ["lighthouse", "mast", "water tower"], "wb2": ["theatre", "water tower", "mast"], "wc": ["mast", "night bell tower"], "wpo": ["mast", "clock tower", "water tower"],
          "wb": ["mast"], "th": ["mast"], "mo": ["lighthouse", "mast", "clock tower"], "pr": ["lighthouse", "mast"], "q": ["lighthouse"], "lg": ["mast", "clock tower"],
          "fm": ["mast", "clock tower", "water tower"]}

# How a place feels (docs/DESIGN.md 7.16, rule 12): tight (a lane, a stair, an arch: the walls are close), open (a square or a court: the walls stand back) or vista (a place that sees the
# town, the sea or a landmark far off). Compression and release gives a walk its rhythm: a way is a run of tight places that opens, and what it opens on is a view or a square.
FEEL = {"fm": "open", "gW": "tight", "wf": "tight", "ms": "open", "wp": "open", "sc": "tight", "wb": "vista", "lp": "open", "gE": "tight", "ef": "tight", "l1": "open", "l2": "tight", "l3": "open", "l4": "tight",
        "wt": "vista", "lg": "vista", "mo": "vista", "nb": "vista", "w0": "tight", "wa": "vista", "wb2": "vista", "wc": "vista", "wd": "vista", "ws": "tight", "uh": "open", "gh": "tight", "cs": "tight", "wpo": "vista", "j0": "tight",
        "tv": "open", "ct": "tight", "wg": "tight", "mh": "open", "gt": "open", "cu": "open", "cl": "tight"}
MAIN_WAYS = {"west": ["j0", "fm", "gW", "wf", "ms", "wp", "sc", "wb"], "east": ["j0", "fm", "lp", "gE", "ef", "l1", "l2", "l3", "l4", "wt"],
             "north": ["j0", "fm", "lp", "gE", "w0", "wa", "wb2", "wc", "wd", "ws", "uh", "gh", "cs", "wpo"]}

# The reveals (docs/DESIGN.md 7.16, rule 15): a place where the player is shown a great view after a run of tight places. (place, what it shows, the tight place before it, what frames it).
# `town_view.py --check` holds each by rays against the study town: from the place all of what it shows are seen, and from the place before it at most one is.
VISTAS = [
    ("fm", ["mast", "water tower", "lighthouse"], "j0", "the lane behind the sea gate opens on the square: the first look at the town, the water tower and, over the roofs of the quay, the lighthouse"),
    ("wa", ["lighthouse", "mast", "water tower", "theatre", "night bell tower"], "w0", "the first tower of the wall walk, 23 m up: the harbour, the bay and the headland under the walk, and every landmark of the town above its roofs"),
    ("wpo", ["mast", "clock tower", "lighthouse", "night bell tower"], "cs", "the watch post on the cliff, at the end of the stair: the whole town in both moments, and the sea behind it"),
    ("mo", ["mast", "theatre", "night bell tower", "lighthouse"], "q", "the beacon at the end of the mole: the town from the sea, as the traveller saw it from a ship; the best look at what the game asks"),
    ("lg", ["lighthouse", "mast", "clock tower"], "wln", "the land gate: the road out of the valley before the player, the mast and the sea behind"),
]

TIERS = ((0.0, 14.0, "low"), (14.0, 30.0, "middle"), (30.0, 99.0, "high"))
KINDS = ("walk", "stair", "lift", "wall", "roof", "gate", "link", "drop", "bonly", "aonly", "arcade")


def tier(y):
    for lo, hi, name in TIERS:
        if lo <= y < hi:
            return name
    return "low"


def place(i):
    return NODES[i][2], NODES[i][3], NODES[i][4]


def length(a, b):
    """The metres of a way between two places on the plan, with the climb counted: 1.5 m of way for each metre up."""
    xa, za, ya = place(a)
    xb, zb, yb = place(b)
    return math.hypot(xa - xb, za - zb) + 1.5 * abs(ya - yb)


def adjacency(moment=None, directed=True):
    adj = collections.defaultdict(set)
    for a, b, k, m, one in EDGES:
        if moment and moment not in m:
            continue
        adj[a].add(b)
        if not (one and directed):
            adj[b].add(a)
    return adj


def components(nodes, adj):
    seen, count = set(), 0
    for s in nodes:
        if s in seen:
            continue
        count += 1
        stack = [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
    return count


def independent_loops(moment=None):
    edges = [(a, b) for a, b, k, m, o in EDGES if not moment or moment in m]
    nodes = {x for e in edges for x in e}
    adj = collections.defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    return len(edges) - len(nodes) + components(nodes, adj)


def loop_metres(cycle):
    return 1.3 * sum(math.hypot(NODES[a][2] - NODES[b][2], NODES[a][3] - NODES[b][3]) for a, b in zip(cycle, cycle[1:] + cycle[:1]))


def routes(a, b):
    """The number of ways from a to b that share no connection (a flow of one for each connection, in both directions unless it is one way)."""
    cap = collections.Counter()
    nb = collections.defaultdict(set)
    for x, y, k, m, one in EDGES:
        cap[(x, y)] += 1
        nb[x].add(y)
        nb[y].add(x)
        if not one:
            cap[(y, x)] += 1
    flow = 0
    while True:
        parent = {a: None}
        queue = [a]
        for u in queue:
            for v in nb[u]:
                if v not in parent and cap[(u, v)] > 0:
                    parent[v] = u
                    queue.append(v)
        if b not in parent:
            return flow
        v = b
        while parent[v] is not None:
            u = parent[v]
            cap[(u, v)] -= 1
            cap[(v, u)] += 1
            v = u
        flow += 1


def shortest(src, moment=None):
    dist = {src: 0.0}
    queue = [(0.0, src)]
    adj = adjacency(moment)
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist.get(u, 1e18):
            continue
        for v in adj[u]:
            w = d + length(u, v)
            if w < dist.get(v, 1e18):
                dist[v] = w
                heapq.heappush(queue, (w, v))
    return dist


BEAT_KINDS = ("hub", "puzzle", "keeper", "room", "view", "lure", "roof", "secret", "goal", "gate", "start")
CLOSED = ("gate", "roof", "link", "lift")      # what is shut until a puzzle or a finished way opens it


def reachable(src, moment, closed=CLOSED):
    """The places that a body can walk to from `src` in a moment when the ways of the kinds in `closed` are shut."""
    adj = collections.defaultdict(set)
    for a, b, k, m, o in EDGES:
        if moment not in m or k in closed:
            continue
        adj[a].add(b)
        if not o:
            adj[b].add(a)
    seen, stack = {src}, [src]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return seen


def forced_gates(src, dst, moment):
    """The fewest gates that any walk from `src` to `dst` has to go through in a moment (a gate costs 1, a way of another kind 0; links and lifts open only when a way is finished)."""
    adj = collections.defaultdict(list)
    for a, b, k, m, o in EDGES:
        if moment not in m or k in ("link", "lift"):
            continue
        c = 1 if k == "gate" else 0
        adj[a].append((b, c))
        if not o:
            adj[b].append((a, c))
    dist, queue = {src: 0}, [(0, src)]
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist.get(u, 1e9):
            continue
        for v, c in adj[u]:
            if d + c < dist.get(v, 1e9):
                dist[v] = d + c
                heapq.heappush(queue, (d + c, v))
    return dist.get(dst)


def beat_gaps(seq):
    """The metres between one place of the way that is a beat (anything but a plain node) and the next, along a main way."""
    cum = [0.0]
    for a, b in zip(seq, seq[1:]):
        cum.append(cum[-1] + length(a, b))
    marks = [k for k, n in enumerate(seq) if NODES[n][5] in BEAT_KINDS]
    return [(round(cum[b] - cum[a]), seq[a], seq[b]) for a, b in zip(marks, marks[1:])]


# the way of the water (docs/DESIGN.md 7.16): the aqueduct feeds the water tower, which feeds the locks, which run into the customs canal and the harbour
WATER = ["aq", "wt", "l4", "l3", "l2", "l1", "ef"]


def check_plan():
    """The checks of the plan. Returns (failed, total)."""
    check = Report()
    ids = set(NODES)
    check(all(a in ids and b in ids for a, b, *_ in EDGES), "every way joins two places of the plan")
    check(all(k in KINDS and m in ("AB", "A", "B") for a, b, k, m, o in EDGES), "every way has a known kind and moment")
    check(all(d in DISTRICTS for _, d, *_ in NODES.values()), "every place is in a district")
    und = adjacency(None, directed=False)
    check(components(ids, und) == 1, "the plan is one piece")
    water = [place(k)[2] for k in WATER]
    check(all(a >= b for a, b in zip(water, water[1:])) and place(WATER[-1])[1] < -20.0,
          "the water of the town runs one way, down, from the aqueduct by the water tower and the locks to the customs canal by the harbour")
    for moment in "AB":
        nodes = {x for a, b, k, m, o in EDGES if moment in m for x in (a, b)}
        check(components(nodes, adjacency(moment, directed=False)) == 1, "the plan is one piece in %s" % moment)
        check(nodes >= ids - {i for i in ids if all(moment not in m for a, b, k, m, o in EDGES if i in (a, b))}, "no place is lost in %s" % moment)
    # the shape of the plan
    check(independent_loops() >= 12, "the plan has at least 12 independent loops (%d)" % independent_loops())
    check(independent_loops("A") >= 9 and independent_loops("B") >= 9, "each moment has at least 9 independent loops (A %d, B %d)" % (independent_loops("A"), independent_loops("B")))
    for d in DISTRICTS:
        cross = [1 for a, b, *_ in EDGES if (NODES[a][1] == d) != (NODES[b][1] == d)]
        check(len(cross) >= 3, "%s has at least 3 ways to other districts (%d)" % (DISTRICTS[d], len(cross)))
    check(routes("fm", "rp") >= 2, "two ways from the fish market to the Rock that share no connection (%d)" % routes("fm", "rp"))
    check(sum(1 for a, b, *_ in EDGES if "tt" in (a, b)) == 1, "the belfry has one way in, the tower door (there is no breach: DESIGN 7.17)")
    check(routes("wp", "uh") >= 2 and routes("l1", "uh") >= 2, "the west and the east each have two ways to the upper town")
    # the loops
    rows = collections.Counter(r for _, _, r, _ in LOOPS)
    check(len(LOOPS) == 6 and max(rows.values()) <= 2, "six loops, no row of the table of 3.9 serves more than two of them")
    idx = {frozenset((a, b)): (k, m, o) for a, b, k, m, o in EDGES}
    for name, cycle, _, rule in LOOPS:
        pairs = list(zip(cycle, cycle[1:] + cycle[:1]))
        check(all(frozenset(p) in idx for p in pairs), "%s is closed (every pair is a way)" % name)
        v = loop_metres(cycle)
        check(60 <= v <= 135, "%s is 60 to 135 m (%.0f)" % (name, v))
        check(bool(rule), "%s has one thing that the two moments change" % name)
        stated = any(frozenset(p) in idx and (idx[frozenset(p)][1] != "AB" or idx[frozenset(p)][0] in ("gate", "roof", "drop")) for p in pairs)
        check(stated, "%s has a way that is a gate, a roof link or the way of one moment" % name)
    for name, cycle, _ in BIG_LOOPS:
        pairs = list(zip(cycle, cycle[1:] + cycle[:1]))
        check(all(frozenset(p) in idx for p in pairs), "%s is closed (every pair is a way)" % name)
        check(loop_metres(cycle) >= 250, "%s is a long way round (%.0f m)" % (name, loop_metres(cycle)))
    # dead ends
    degree = collections.Counter()
    for a, b, *_ in EDGES:
        degree[a] += 1
        degree[b] += 1
    dead = [i for i in ids if degree[i] == 1 and NODES[i][5] not in ("start", "goal")]
    check(all(i in REWARDS and REWARDS[i][0] in ("view", "story", "shortcut", "favour") for i in dead), "every dead end gives a view, a story, a shortcut or a favour (%s)" %
          ", ".join(sorted(i for i in dead if i not in REWARDS)) or "none")
    check(all(i in ids for i in REWARDS), "every reward belongs to a place of the plan")
    # one way, and the moments
    one = [(a, b) for a, b, k, m, o in EDGES if o]
    check(len(one) >= 2 and all(idx[frozenset(p)][0] == "drop" for p in one), "the one-way ways are drops (%d)" % len(one))
    check(all(NODES[a][4] > NODES[b][4] for a, b in one), "a one-way way goes down")
    check(any(m == "B" for a, b, k, m, o in EDGES) and any(m == "A" for a, b, k, m, o in EDGES), "each moment has a way of its own")
    check(all(m == "B" or k != "bonly" for a, b, k, m, o in EDGES), "the way of B only is marked B")
    # the length of a straight run
    d = shortest("q", "A")
    straight = d["wt"] + shortest("wt")["wb"] + shortest("wb")["wpo"] + shortest("wpo")["tt"]
    check(500 <= straight <= 1400, "the shortest run that visits the three keepers and the belfry is long enough and not too long (%.0f m)" % straight)
    # the levels
    levels = collections.Counter(tier(NODES[i][4]) for i in ids)
    check(all(levels[t] >= 8 for _, _, t in TIERS), "each of the three tiers has at least 8 places (%s)" % dict(levels))
    # the rhythm of each main way: it is tight and open in turn (at least two releases), it ends on a view, and it never has three tight places in a row
    for way, seq in MAIN_WAYS.items():
        feel = [FEEL.get(i, "tight") for i in seq]
        releases = sum(1 for a, b in zip(feel, feel[1:]) if a == "tight" and b != "tight")
        check(releases >= 2 and feel[-1] in ("vista", "open") and "vista" in feel, "the %s way has a rhythm: %d releases, and a view (%s)" % (way, releases, " ".join(f[0] for f in feel)))
        check(all(feel[k:k + 3] != ["tight"] * 3 for k in range(len(feel))), "the %s way never has three tight places in a row" % way)
        check(all(i in ids for i in seq) and all(frozenset(p) in idx for p in zip(seq, seq[1:])), "the %s way is a chain of ways of the plan" % way)
    # the shortcuts back: each keeper gets a way down to the lower town that opens one way
    for keeper in ("wb", "wt", "wpo"):
        check(any(a == keeper and o for a, b, k, m, o in EDGES), "%s has a shortcut down (a one-way drop)" % NODES[keeper][0])
    # no way round the puzzles (DESIGN 7.10, a puzzle is a threshold and not a tunnel): with every gate, roof link, link and lift shut, no keeper and not the belfry can be walked to from the
    # fish market, in the past or in the present (before this check the theatre led round the gatehouse in both moments and the underground of B led into the bastion of the west)
    for moment in "AB":
        got = reachable("fm", moment)
        for post in ("wb", "wt", "wpo", "tt"):
            check(post not in got, "with every gate shut %s cannot be walked to from the fish market in %s" % (NODES[post][0], moment))
    for post in ("wb", "wt", "wpo"):
        for moment in "AB":
            check((forced_gates("fm", post, moment) or 0) >= 1, "every walk to %s crosses at least one gate in %s (it crosses %s)" % (NODES[post][0], moment, forced_gates("fm", post, moment)))
    # R2 (DESIGN 7.11): a main way has a beat (a place that is more than a node) at least every 60 m
    for way, seq in MAIN_WAYS.items():
        gaps = beat_gaps(seq)
        check(max(g[0] for g in gaps) <= 60, "the %s way has a beat at least every 60 m (the longest stretch is %d m, %s to %s)" % ((way,) + max(gaps)))
    # the harbour is the only place outside the town that the player may go to: every place of the quay but the start gives a reward
    quay = [i for i in ids if NODES[i][4] < -3.5]
    check(all(i in REWARDS or i in ("q", "sg") for i in quay), "every place of the quay but the start and the gate gives a reward (%s)" % (", ".join(sorted(i for i in quay if i not in REWARDS and i not in ("q", "sg"))) or "none"))
    # the reveals: a place of the plan that is a vista, after a tight place, and that sees at least two landmarks of the plan
    for where, shows, before, _ in VISTAS:
        check(where in ids and before in ids, "the reveal %s and the place before it (%s) are places of the plan" % (where, before))
        check(FEEL.get(where) in ("vista", "open") and len(shows) >= 2 and all(s in LANDMARKS for s in shows), "the reveal %s is a view or a square and shows at least two landmarks of the plan" % where)
    check(sum(1 for w, *_ in VISTAS if FEEL.get(w) == "vista") >= 4, "at least four of the six reveals are vistas")
    # the lures
    check(all(s in LANDMARKS for v in SIGHTS.values() for s in v) and all(i in ids for i in SIGHTS), "the sights name places and landmarks of the plan")
    return check.failed, check.total


def run():
    """Prints the plan, its loops and its checks; returns 1 when a check fails (the entry of `dlmap plan`)."""
    failed, total = check_plan()
    degree = collections.Counter()
    for a, b, *_ in EDGES:
        degree[a] += 1
        degree[b] += 1
    print("%d places, %d ways, %d independent loops (A %d, B %d), %d dead ends" % (len(NODES), len(EDGES), independent_loops(), independent_loops("A"), independent_loops("B"),
                                                                                    sum(1 for i in NODES if degree[i] == 1)))
    for name, cycle, row, _ in LOOPS:
        print("  %-22s %4.0f m  row %-6s" % (name, loop_metres(cycle), row))
    for name, cycle, _ in BIG_LOOPS:
        print("  %-22s %4.0f m" % (name, loop_metres(cycle)))
    print("  gates that every walk to a keeper crosses (past/present): " + ", ".join("%s %s/%s" % (k, forced_gates("fm", k, "A"), forced_gates("fm", k, "B")) for k in ("wb", "wt", "wpo")) +
          "  (one for each way: the teach and the twist of a way are forced by the route solver's proof and not by the plan: KI-35)")
    print("%d checks of the plan, %d failed" % (total, len(failed)))
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0
