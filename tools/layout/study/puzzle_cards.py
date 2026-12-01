"""puzzle_cards.py - the puzzles of the map as data (docs/DESIGN.md 8): one card for each beat, held to the table of twelve years and to the plan.

A card says where a puzzle is (a place of tools/layout/study/map_graph.py), which of the three nouns it is about (a thing, a person, the lantern), what the ruin of B shows with no cause, what
to do in A, what that becomes in B (worked out here by the same rows as scene/Ledger.h, so that a card cannot say what the table does not), the first plan that fails and why (it is run through
the same rows and must come out differently), what a wrong try costs, the clue that is in B, and whether it is a moment of understanding. The checks hold the cards to the rules of the design
language (8.0): one noun to teach it and one way to deepen it, three beats and a keeper, a wrong plan that is safe, every row of the table used, the steps within the limits of section 11, and a
shortcut home that means something.

    python tools/layout/study/puzzle_cards.py         the cards, the favours and their checks (about a second); exit code 1 when a check fails
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_graph as mg  # noqa: E402

# ---- the twelve years, as in scene/Ledger.h MakeTable (the same rows in the same order: a change there is a change here)
SOIL, SUN, ROOF, WALL, SEA = 1, 2, 4, 8, 16
SITE = {"soil": SOIL, "sun": SUN, "roof": ROOF, "wall": WALL, "sea": SEA}
SEA_REACH = 0.0  # a place lower than this was under the sea of the storm
BAD = ROOF | SEA
RULES = [
    ("OliveSeed", SOIL | SUN, BAD, "tree"), ("OliveSeed", 0, 0, "nothing"),
    ("FigSeed", SOIL | SUN, BAD, "tree"), ("FigSeed", 0, 0, "nothing"),
    ("VineSeed", SOIL | SUN | WALL, BAD, "tree"), ("VineSeed", SOIL | SUN, BAD, "tangle"), ("VineSeed", 0, 0, "nothing"),
    ("TarredTimber", 0, 0, "stands"), ("RawTimber", ROOF, 0, "stands"), ("RawTimber", 0, 0, "gone"),
    ("Cordage", ROOF, 0, "stands"), ("Cordage", 0, 0, "gone"), ("Canvas", ROOF, 0, "stands"), ("Canvas", 0, 0, "gone"),
    ("Basket", ROOF, 0, "stands"), ("Basket", 0, 0, "gone"),
    ("IronShut", 0, 0, "stuck shut"), ("IronOpen", 0, 0, "stuck open"),
    ("BallastCrate", ROOF, 0, "stands"), ("BallastCrate", 0, 0, "heap"),
    ("Boat", SEA, 0, "gone"), ("Boat", 0, 0, "stands"),
]
TREES = {"OliveSeed": (2.4, 1.2, [2.4]), "FigSeed": (4.0, 0.0, [1.2, 2.3, 3.4]), "VineSeed": (6.0, 0.0, [1.2, 2.4, 3.6, 4.8, 6.0])}  # top, from, places to stand
KEEPERS = [("Gardener", "OliveSeed", SOIL | SUN | WALL), ("Gardener", "FigSeed", SOIL | SUN | WALL), ("Gardener", "VineSeed", SOIL | SUN | WALL),
           ("Carpenter", "RawTimber", ROOF), ("Carpenter", "TarredTimber", ROOF), ("Fisherman", "Boat", SUN), ("Cooper", "Basket", ROOF), ("Cooper", "RawTimber", ROOF)]
PROPOSED_KEEPERS = [("Roofer", "TarredTimber", ROOF), ("Sailmaker", "Canvas", ROOF), ("Tanner", "Canvas", ROOF)]  # rows that the favours below need and the ledger does not have yet
MAX_RISE = 1.2           # section 11: a step of the main path
LONG_GAP = 5.0           # a gap that one circle of the lantern (radius 3.5 m) can hold, with a metre to spare each side
CIRCLE = 3.5


def age(stuff, sites):
    for s, need, forbid, becomes in RULES:
        if s == stuff and (sites & need) == need and (sites & forbid) == 0:
            return becomes
    return "stands"                                     # what no row touches is as it was


def holds(b):
    return b in ("stands", "heap", "stuck shut")


def outcome(act, place):
    """What an act in A becomes in B. act: (kind, stuff, "site names", [node]) with kind age, prop, dam, run or entrust (stuff is then (trade, stuff))."""
    kind = act[0]
    names = act[2].split() if len(act) > 2 and act[2] else []
    at = act[3] if len(act) > 3 else place
    s = sum(SITE[n] for n in names)
    if mg.NODES[at][4] < SEA_REACH:
        s |= SEA
    if kind == "age":
        return age(act[1], s)
    if kind == "prop":
        return "load stands" if holds(age(act[1], s)) else "load fallen"
    if kind == "dam":
        return "silt bank" if holds(age(act[1], s)) else "dry bed"
    if kind == "run":
        return "dry bed"
    if kind == "entrust":
        trade, stuff = act[1]
        for t, st, place_sites in KEEPERS:
            if t == trade and st == stuff:
                return age(stuff, place_sites | (SEA if mg.NODES[at][4] < SEA_REACH else 0))
        return "refused"
    return act[1] if len(act) > 1 else "none"           # the things that are not the ledger: a switch, a winch worked in A, a lantern put down


# ---- the cards
# id, way, beat, place, noun, rule | seen in B | do in A | act | becomes | trap | trap becomes | what a wrong try costs | clue in B | the moment of understanding | because twelve years ...
# act and trap are (kind, stuff, "sites", [where]) as above; None where the card has no ledger act. air: crates and the barricade for a switch in the air. gap: metres to be held by a circle.
# reach: the height that a tree must give, from a ledge of `start` metres.
def C(id, way, beat, place, noun, rule, seen, do, act=None, becomes=None, trap=None, trap_becomes=None, cost="a step back", clue="", aha=None, why="", **extra):
    d = dict(verb=extra.pop("verb", "look"), id=id, way=way, beat=beat, place=place, noun=noun, rule=rule, seen=seen, do=do, act=act, becomes=becomes, trap=trap, trap_becomes=trap_becomes, cost=cost, clue=clue, aha=aha, why=why)
    d.update(extra)
    return d


CARDS = [
    # ---- the teaching ground (7.12): one idea for each station, each taught where nothing can go wrong
    C("T0", "ground", "T0", "q", "look", "none", "three dark lamps on a mast, a heap of wreck, a winch, black piles where pale posts are stubs, one lit window", "look",
      clue="the black piles stand and the pale posts are stubs", why="what is tarred lasts", verb="look"),
    C("T1", "ground", "T1", "q", "look", "none", "the heap shuts the way west in B only", "press Tab: in A the heap is not there", clue="the quay alive in A", why="one moment closes a way and the other opens it", verb="switch"),
    C("T2", "ground", "T2", "ov", "person", "growth", "a woman old at the door of the lit window, a stout olive beside her", "plant her olive in her pot", ("age", "OliveSeed", "soil sun"), "tree",
      ("age", "OliveSeed", "soil sun", "q"), "nothing", "the seed is back in the bag", "the olive is a step to a shortcut", "the same pot on the quay grows nothing: the sea of the storm salted it",
      "a seed grows where the earth has sun and no salt", reach=2.4, start=1.2, cost_kind="returned", verb="plant"),
    C("T3", "ground", "T3", "sg", "thing", "rust", "the portcullis stands raised, rusted open", "turn the winch of the sea gate", ("age", "IronOpen", ""), "stuck open", clue="a faint glow on the raised gate",
      why="iron stays as it was left", verb="turn"),
    C("T4", "ground", "T4", "pr", "light", "lantern", "the end of the pier is fallen into the sea; in the circle it stands", "set the lantern down at the edge of the gap in A, then switch", gap=3.0,
      clue="a ring of warm light with a floor in it", why="the circle holds the past", verb="place"),
    C("T5", "ground", "T5", "fm", "look", "none", "the lower town opens: the lures, three stairs, the mast", "look", clue="the three stairs each with an emblem", why="a place to choose", verb="look"),
    C("T6", "ground", "T6", "t6", "thing", "air", "a house has fallen across the lane; its heap is a floor", "stack two crates at the barricade in A, jump from the top and switch in the air",
      ("age", "BallastCrate", ""), "heap", air=dict(stack=2, barrier=2.4), aha="in the air the past is still there to stand on", clue="the heap of the fallen house at the height of the stack",
      why="one jump can end in the other moment", verb="push"),
    C("T7", "ground", "T7", "fm", "look", "none", "the three stairs open together", "choose", clue="each stair has its emblem", why="three ways, any order", verb="look"),
    # ---- west: PERSON. a thing is kept by the person whose trade keeps it
    C("W1", "west", "teach", "wg", "thing", "growth", "a stair of three limbs at a terrace wall of 3.4 m, a bare planter at its foot", "plant the fig in the planter in the sun", ("age", "FigSeed", "soil sun wall"), "tree",
      clue="the planter has a gold ring in the earth", why="a seed grows where it has sun", reach=3.4, start=0.0, verb="plant"),
    C("W2", "west", "twist", "sc", "thing", "keeping", "the scaffold under the shed roof stands; the one in the open is a stain", "lay the raw plank on the sheltered scaffold", ("age", "RawTimber", "roof"), "stands",
      ("age", "RawTimber", ""), "gone", "the plank is gone and a new one is on the cart", "black beams and the covered scaffold stand", "what lasts is covered or black, and what is raw in the open is a stain",
      "raw timber rots in the open and keeps under a roof", cost_kind="returned", verb="lay"),
    C("W3", "west", "test", "mh", "person", "keeper", "a vine on the wall behind the market hall, footholds every 1.2 m", "give the vine seed to the gardener", ("entrust", ("Gardener", "VineSeed"), "", "mh"), "tree",
      ("age", "VineSeed", "soil sun", "mh"), "tangle", "the tangle is a wall of leaves: the seed is gone and a second bag lies on the bench", "the vine is a ladder to the weather glass",
      "the person who keeps it puts it where it grows", "a gardener plants in his own walled garden", reach=5.0, start=0.0, cost_kind="returned", verb="give"),
    C("W4", "west", "keeper", "wb", "person", "favour", "the weather glass hangs in its house; the carpenters' scaffolds are gone", "hang the weather glass back in A", clue="the warden at his post, lit and manned",
      why="the trouble that kept him from his instrument is gone", verb="hang"),
    # ---- east: THING. water carries weight, and what it carries is what it leaves
    C("E1", "east", "teach", "ef", "thing", "rust", "a heap of stone in the dry bed of the canal: a step", "push the ballast crate into the canal in A", ("age", "BallastCrate", ""), "heap", step=1.2,
      clue="a faint glow on the heap", why="a crate is timber and stone: the timber rots and the stone stays", verb="push"),
    C("E2", "east", "twist", "ml", "thing", "keeping", "a black plank between two roofs stands; a pale one beside it is a stub", "lay the tarred plank, not the pale one", ("age", "TarredTimber", ""), "stands",
      ("age", "RawTimber", ""), "gone", "the plank falls in the mill race: a step back to the cart", "the black plank stands and the pale one is gone", "tar keeps timber", "tar keeps timber out in the weather", verb="lay"),
    C("E3", "east", "test", "l3", "thing", "silt", "a bank of silt as high as a dam of stone in the chamber of the third lock, behind a sluice that is shut", "dam the lock with ballast crates, and shut the sluice",
      ("dam", "BallastCrate", ""), "silt bank", ("dam", "RawTimber", ""), "dry bed", "the dam of boards is gone and the chamber is a dry bed with no step", "the bank is the step to the wicket",
      "a dam of timber leaves a bed and a dam of stone leaves a bank", "water leaves silt behind what holds it", step=1.2, verb="dam"),
    C("E4", "east", "keeper", "wt", "thing", "rust", "the sluice of the third lock stuck shut; the barge is not in the chamber", "shut the sluice in A so that the barge floats free", ("age", "IronShut", ""), "stuck shut",
      clue="the tide board of the water tower reads true", why="iron stays as it was left", verb="turn"),
    # ---- north: LIGHT. a circle is a piece of the past that can be put down anywhere
    C("N1", "north", "teach", "gh", "thing", "air", "a loading door above the gatehouse balcony; under it the heap of a crate", "push the crate under the balcony in A, jump and switch in the air", ("age", "BallastCrate", ""), "heap",
      air=dict(stack=1, barrier=1.2), clue="the heap under the balcony", why="the stone of a crate stays", verb="push"),
    C("N2", "north", "twist", "uh", "thing", "prop", "a stone lintel lies across the lane under the side arch", "lay a slab of stone under the lintel in A to hold it up", ("prop", "Stone", ""), "load stands",
      ("prop", "RawTimber", ""), "load fallen", "the lintel lies across the lane: back to A", "a stone slab under the lintel", "a thing held up by timber falls and one held up by stone stands",
      "timber props rot and stone props stand", verb="lay"),
    C("N3", "north", "test", "th", "light", "lantern", "the stage house has lost its roof: a stair and a catwalk are gone, 5.6 m apart", "put the lantern down in A at the one place that holds both", gap=5.6,
      gaps=((20.0, 41.0, 26.0), (24.0, 38.0, 28.5)), trap="the lantern at the first gap only: the other is open", trap_becomes="open", cost="a step back: Tab, take the lantern, put it again",
      aha="the circle is a piece of the past that can be put down where it is needed", clue="the circle of the lens, with a floor at each end", why="the circle holds a floor, a stair and a rope", verb="place"),
    C("N4", "north", "keeper", "wpo", "light", "favour", "the awning is down; the top row is a way to the cliff stair", "lower the winch of the awning in A (the top row is reached through the circle)",
      ("age", "IronOpen", ""), "stuck open", gap=4.0, clue="the watch captain at his post, lit and manned", why="iron stays as it was left", verb="turn"),
    # ---- the loops that the player can feel (7.16 rule 3), each an optional small puzzle of one row
    C("L1", "loop", "loop", "cu", "thing", "rust", "the cooper's gate stands open in B", "open the cooper's gate in A and leave it", ("age", "IronOpen", ""), "stuck open", ("age", "IronShut", ""), "stuck shut",
      "the gate is shut in B: back to A", "an open gate rusted fast", "iron stays as it was left", "iron stays as it was left", loop="L1 lower town", verb="turn"),
    C("L2", "loop", "loop", "r1", "thing", "rot", "the plank between the roofs is gone; a heap of fallen tiles is the step", "cross on the raw plank in A", ("age", "RawTimber", ""), "gone",
      clue="a heap of tiles under the gap", why="raw timber in the open rots", loop="L2 west roofs", same_as="W2", verb="lay"),
    C("L3", "loop", "loop", "wl", "thing", "silt", "the well is a dry shaft with a stair of silt, the cistern a basin, the gorge a floor", "nothing to do: the way is B's", ("run",), "dry bed",
      clue="a draught from the shaft", why="water that ran leaves a dry bed", loop="L3 west underground", verb="walk"),
    C("L4", "loop", "loop", "ml", "thing", "keeping", "a tarred plank holds in both", "lay the tarred plank", ("age", "TarredTimber", ""), "stands", clue="the black plank stands where the pale one is a stub", loop="L4 east mills", same_as="E2", why="tar keeps timber", verb="lay"),
    C("L5", "loop", "loop", "tn", "thing", "growth", "a vine of 6 m on the wall of the tannery lane", "plant the vine seed at the foot of the wall in the sun", ("age", "VineSeed", "soil sun wall"), "tree",
      ("age", "VineSeed", "soil sun"), "tangle", "a tangle: a second bag lies on the bench", "a vine on the wall", "a vine needs a wall to climb", "a vine climbs a wall", loop="L5 tanners", reach=3.0, start=0.0, cost_kind="returned", verb="plant"),
    C("L6", "loop", "loop", "nw", "thing", "damage", "the top of the wall has fallen and a heap passes the iron gate", "leave the iron gate of the wall top shut in A", clue="a heap of fallen stones under the gate",
      why="a wall that is not kept falls", loop="L6 north wall", verb="turn"),
]
WAYS = ("west", "east", "north")
OWN_NOUN = {"west": "person", "east": "thing", "north": "light"}
OWN_VERB = {"west": "entrust", "east": "dam", "north": "lantern"}     # the act that only this way asks for (T4 teaches the lantern)
RULE_FAMILIES = {"growth", "rot", "keeping", "rust", "prop", "silt", "sea", "keeper"}
CARD_FAMILY = {"growth": "growth", "keeping": "keeping", "rust": "rust", "prop": "prop", "silt": "silt", "keeper": "keeper", "rot": "rot"}

# ---- the favours (4): seven in all: the woman of the lit window and three pairs. A pair wants one resource, and a household may have it from one hand only
FAVOURS = [
    ("F0", "ground", "the woman of the lit window", "Gardener", "ov", "OliveSeed", "person"),
]
PAIRS = [
    # district, the resource, (place, trade, what the household gives), (place, trade, what it gives): one gives a place, one a person
    ("west", "RawTimber", ("mh", "Carpenter", "place", "a dry shed: its roof is a shelter for the rest of the way"), ("wg", "Cooper", "person", "a cellar with a lit window")),
    ("east", "TarredTimber", ("l1", "Roofer", "place", "a footbridge over the first lock that stands in B"), ("l4", "Carpenter", "person", "a lit window over the fourth lock")),
    ("north", "Canvas", ("th", "Sailmaker", "place", "an awning that shelters the top row"), ("tn", "Tanner", "person", "a lit window in the tannery")),
]
# ---- the rooms to enter: six (7.9)
INTERIORS = {
    "wb": ("signal house", "shortcut", "the way down through its own stair from the warden's post"),
    "wt": ("water tower", "shortcut", "the way down by the pipe stair to the first lock"),
    "wpo": ("watch room", "shortcut", "the dark passage under the post to the backstage of the theatre (only the lantern lights it)"),
    "dg": ("customs house", "teaching", "the ledger of the last fair: what he stamps in A is the mark in B (T3)"),
    "ww": ("weaver's room", "story", "the loom: the cloth in A is the rag in B"),
    "cl": ("cooper's room", "favour", "the barrels and the cellar of the cooper (the pair of the west)"),
}
# ---- the shortcuts home (7.4): open forward, and worth it: (from, to, the place that is seen from afar and walked through, what opens it)
SHORTCUTS = [
    ("wb", "gW", "wb", "W4"),     # the signal house: the beacon of the west
    ("wt", "l1", "wt", "E4"),     # the water tower: the landmark of the east
    ("wpo", "th", "th", "N4"),    # the backstage of the theatre: the beacon of the north (the awning)
]
BEACONS = {"wb": "the signal house with the scaffolds", "wt": "the water tower with the barge under it", "th": "the great awning across the cliff"}
WALK_BACK_SECONDS = 20.0
WALK_SPEED = 4.4


def card(id):
    return next(c for c in CARDS if c["id"] == id)


def rows_of_the_header():
    """The rows, the trees and the keepers of src/scene/Ledger.h, read from the C++ (None when the file is not there: the study runs alone too)."""
    import re
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "src", "scene", "Ledger.h")
    if not os.path.isfile(path):
        return None
    text = open(path, encoding="utf-8").read()
    flags = {"kSoil": SOIL, "kSun": SUN, "kRoof": ROOF, "kWall": WALL, "kSea": SEA, "kBad": BAD, "0": 0}
    def sites(expr):
        return sum(flags[t.strip()] for t in expr.split("|"))
    def words(name):
        return re.sub(r"(?<!^)([A-Z])", r" \1", name).lower()
    rules = [(m.group(1), sites(m.group(2)), sites(m.group(3)), words(m.group(4))) for m in re.finditer(r"\{Stuff::(\w+), ([\w |]+), ([\w |]+), Becomes::(\w+)\}", text)]
    keepers = [(m.group(1), m.group(2), sites(m.group(3))) for m in re.finditer(r"\{Trade::(\w+), Stuff::(\w+), ([\w |]+)\}", text)]
    trees = {}
    for m in re.finditer(r"\{TreeKind::\w+, Stuff::(\w+), ([\d.]+)f, ([\d.]+)f, \{([\d.f, ]+)\}\}", text):
        trees[m.group(1)] = (float(m.group(2)), float(m.group(3)), [float(x.rstrip("f")) for x in m.group(4).split(",")])
    return rules, keepers, trees


def along_the_way(src):
    """The metres from `src` to every place by the ways that a player walks to the keeper: not by a link or a drop (they open when a way is finished)."""
    import heapq
    adj = {}
    for a, b, k, m, one in mg.EDGES:
        if k in ("link", "drop", "bonly", "aonly", "lift"):
            continue
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    dist, queue = {src: 0.0}, [(0.0, src)]
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist.get(u, 1e18):
            continue
        for v in adj.get(u, []):
            w = d + mg.length(u, v)
            if w < dist.get(v, 1e18):
                dist[v] = w
                heapq.heappush(queue, (w, v))
    return dist


def check_cards():
    failed, total = [], 0

    def check(ok, what):
        nonlocal total
        total += 1
        if not ok:
            failed.append(what)

    header = rows_of_the_header()
    if header is not None:
        rules, keepers, trees = header
        check(rules == RULES, "the rows of the table here are the rows of scene/Ledger.h (%d rows)" % len(rules))
        check(keepers == KEEPERS, "the keepers here are the keepers of scene/Ledger.h (%d)" % len(keepers))
        check(trees == TREES, "the trees here are the trees of scene/Ledger.h (%d)" % len(trees))
    ids = [c["id"] for c in CARDS]
    check(len(ids) == len(set(ids)), "every card has its own id")
    check(all(c["place"] in mg.NODES for c in CARDS), "every card is at a place of the plan")
    check(all(c["noun"] in ("look", "thing", "person", "light") for c in CARDS), "every card has a noun")
    check(all(c["why"] and c["seen"] and c["do"] for c in CARDS), "every card says what is seen, what is done and why")
    # the shape of the ground and of the three ways
    check([c["beat"] for c in CARDS if c["way"] == "ground"] == ["T%d" % k for k in range(8)], "the teaching ground has the stations T0 to T7 in order")
    for way in WAYS:
        beats = [c["beat"] for c in CARDS if c["way"] == way]
        check(beats == ["teach", "twist", "test", "keeper"], "%s has three beats and a keeper in order (%s)" % (way, " ".join(beats)))
        cs = [c for c in CARDS if c["way"] == way]
        district = {"west": "W", "east": "E", "north": "N"}[way]
        check(all(mg.NODES[c["place"]][1] == district for c in cs), "%s: every beat is in its own district" % way)
        check(len({c["place"] for c in cs}) == 4, "%s: four places" % way)
        dist = along_the_way("fm")
        keeper = max(cs, key=lambda c: dist.get(c["place"], 0))
        check(keeper["beat"] == "keeper", "%s: the keeper is the farthest of the four from the fish market" % way)
        check(sum(1 for c in cs if c["noun"] == OWN_NOUN[way]) >= 2, "%s: its noun (%s) is in at least two of its four beats" % (way, OWN_NOUN[way]))
        check(any(c["aha"] for c in cs if c["beat"] in ("twist", "test")), "%s has a moment of understanding in its twist or its test" % way)
        check(not any(c["act"] and c["act"][0] == "entrust" for c in cs if way != "west") and not any(c["act"] and c["act"][0] == "dam" for c in cs if way != "east"),
              "%s: the acts of the other ways are not asked here" % way)
    check(len({OWN_NOUN[w] for w in WAYS}) == 3, "the three ways each deepen another noun")
    for way in WAYS:
        verbs = [c["verb"] for c in CARDS if c["way"] == way]
        check(len(set(verbs)) >= 4 or (len(set(verbs)) >= 3 and way == "east"), "%s asks for different things to do (%s)" % (way, " ".join(verbs)))
    check(len({c["verb"] for c in CARDS if c["way"] == "ground"} - {"look"}) >= 4, "the teaching ground uses at least four verbs (%s)" % " ".join(sorted({c["verb"] for c in CARDS if c["way"] == "ground"})))
    own = {"west": "give", "east": "dam", "north": "place"}
    for w, v in own.items():
        check(all(c["verb"] != v for c in CARDS if c["way"] in WAYS and c["way"] != w), "the verb %s belongs to the %s way only" % (v, w))
    unique = [c for c in CARDS if not c.get("same_as")]
    check(len(unique) + len(FAVOURS) + 2 * len(PAIRS) <= 32, "the budget: %d puzzles and %d favours, at most 32 in all" % (len(unique), len(FAVOURS) + 2 * len(PAIRS)))
    for w, verb in OWN_VERB.items():
        kinds = {c["act"][0] if c["act"] else ("lantern" if c["rule"] == "lantern" else "") for c in CARDS if c["way"] == w}
        check(verb in kinds, "%s has its own verb (%s)" % (w, verb))
    ground = {c["noun"] for c in CARDS if c["way"] == "ground"}
    check({"thing", "person", "light"} <= ground, "the teaching ground teaches the three nouns (%s)" % ", ".join(sorted(ground)))
    check(sum(1 for c in CARDS if c["way"] == "ground" and c["aha"]) >= 1 and sum(1 for c in CARDS if c["aha"]) >= 6, "the moments of understanding: at least six in all (%d)" % sum(1 for c in CARDS if c["aha"]))
    # the twelve years: what is said is what the table says, and the first plan fails for the table's reason
    wrong = []
    for c in CARDS:
        if c["act"] and c["act"][0] != "none" and c["becomes"] and c["rule"] not in ("lantern", "air"):
            got = outcome(c["act"], c["place"])
            if got != c["becomes"]:
                wrong.append("%s says %s, the table says %s" % (c["id"], c["becomes"], got))
        if c["act"] and c["rule"] == "air":
            got = outcome(c["act"], c["place"])
            if got != c["becomes"]:
                wrong.append("%s says %s, the table says %s" % (c["id"], c["becomes"], got))
        if c["trap"] and isinstance(c["trap"], tuple):
            got = outcome(c["trap"], c["place"])
            if got != c["trap_becomes"] or got == c["becomes"]:
                wrong.append("%s: the first plan should be %s and differ from %s, the table says %s" % (c["id"], c["trap_becomes"], c["becomes"], got))
    check(not wrong, "every card agrees with the table of twelve years (%s)" % ("; ".join(wrong) or "all"))
    teach_without_trap = [c["id"] for c in CARDS if c["beat"] in ("teach",) and c["way"] in WAYS and c["trap"]]
    check(not teach_without_trap, "a teaching beat cannot go wrong: no first plan (%s)" % (", ".join(teach_without_trap) or "none"))
    check(all(c["trap"] for c in CARDS if c["beat"] in ("twist", "test")), "a twist and a test each have a natural first plan that fails")
    check(all(c.get("cost_kind", "step") in ("step", "returned") for c in CARDS if c["trap"]), "a wrong try costs a step back or gives the thing back, never more")
    check(all(c["clue"] for c in CARDS), "the clue is in B (every card says what B shows)")
    # the rows of the table
    used = set()
    for c in CARDS:
        if c["rule"] in CARD_FAMILY:
            used.add(CARD_FAMILY[c["rule"]])
        if c["trap"] and isinstance(c["trap"], tuple) and outcome(c["trap"], c["place"]) == "nothing" and mg.NODES[c["trap"][3] if len(c["trap"]) > 3 else c["place"]][4] < SEA_REACH:
            used.add("sea")
    check(RULE_FAMILIES <= used, "every row of the table is asked at least once (%s)" % (", ".join(sorted(RULE_FAMILIES - used)) or "all"))
    # steps, trees, gaps and the air
    for c in CARDS:
        if c.get("reach") is not None:
            top, frm, stands = TREES[c["act"][1] if c["act"][0] == "age" else c["act"][1][1]]
            rises = [b - a for a, b in zip([frm] + stands, stands)]
            check(max(rises) <= MAX_RISE + 1e-9 and frm <= c.get("start", 0.0) + 1e-9 and stands[-1] >= c["reach"] - 0.05, "%s: the tree gives %.1f m in steps of at most %.1f m" % (c["id"], c["reach"], MAX_RISE))
        if c.get("step") is not None:
            check(c["step"] <= MAX_RISE, "%s: a step of %.1f m is within the limit" % (c["id"], c["step"]))
        if c.get("air"):
            a = c["air"]
            check(a["stack"] * MAX_RISE >= a["barrier"] - 0.05 and MAX_RISE <= 1.5, "%s: %d crate(s) of 1.2 m reach the barricade of %.1f m, and the jump (1.5 m) is more than a crate" % (c["id"], a["stack"], a["barrier"]))
        if c.get("gap") is not None and c.get("gaps") is None:
            check(c["gap"] <= LONG_GAP, "%s: the gap of %.1f m is held by one circle" % (c["id"], c["gap"]))
        if c.get("gaps"):
            (x0, z0, y0), (x1, z1, y1) = c["gaps"]
            d = ((x0 - x1) ** 2 + (z0 - z1) ** 2 + (y0 - y1) ** 2) ** 0.5
            check(d <= 2 * CIRCLE - 1.0 and d > CIRCLE, "%s: two gaps %.1f m apart are held by one circle placed between them (and not by a circle on either)" % (c["id"], d))
    # the loops each have a card at their own place
    for name, cycle, row, rule in mg.LOOPS:
        cs = [c for c in CARDS if c.get("loop") == name]
        check(len(cs) == 1 and cs[0]["place"] in cycle, "%s has one card, at a place of the loop" % name)
    # the favours: seven, and each pair is one resource asked by two hands
    table = KEEPERS
    check(len(FAVOURS) + 2 * len(PAIRS) == 7, "seven favours: the woman of the lit window and three pairs (%d)" % (len(FAVOURS) + 2 * len(PAIRS)))
    for district, resource, a, b in PAIRS:
        check(all(p[0] in mg.NODES and mg.NODES[p[0]][1] == {"west": "W", "east": "E", "north": "N"}[district] for p in (a, b)), "the pair of the %s is in the %s" % (district, district))
        check({a[2], b[2]} == {"place", "person"}, "the pair of the %s gives one place and one person (they cannot be ranked)" % district)
        for p in (a, b):
            has = any(t == p[1] and s == resource for t, s, _ in table)
            proposed = any(t == p[1] and s == resource for t, s, _ in PROPOSED_KEEPERS)
            check(has or proposed, "%s takes %s (%s)" % (p[1], resource, "in the table" if has else "a row to add to the ledger"))
    needed = [(t, s) for _, res, a, b in PAIRS for t, s in ((a[1], res), (b[1], res)) if not any(t == tt and s == ss for tt, ss, _ in table)]
    check(all(p[4] in mg.NODES for p in FAVOURS), "the woman of the lit window is at a place of the plan")
    # the rooms and the shortcuts home
    check(len(INTERIORS) == 6 and all(k in mg.NODES for k in INTERIORS), "six rooms to enter, all at places of the plan")
    check(sum(1 for v in INTERIORS.values() if v[1] == "shortcut") == 3 and sum(1 for v in INTERIORS.values() if v[1] == "teaching") >= 1, "three rooms are the way home of a keeper and one teaches")
    for a, b, through, opened in SHORTCUTS:
        edge = [e for e in mg.EDGES if e[0] == a and e[1] == b]
        check(len(edge) == 1 and edge[0][4] == 1 and edge[0][2] == "drop", "the shortcut %s to %s is a one-way drop" % (a, b))
        check(mg.length(a, b) <= WALK_BACK_SECONDS * WALK_SPEED, "the shortcut %s to %s is at most %.0f s of walking (%.0f m)" % (a, b, WALK_BACK_SECONDS, mg.length(a, b)))
        check(through in BEACONS or through in mg.LANDMARKS, "the shortcut %s to %s goes through a building that is seen from afar (%s)" % (a, b, through))
        check(card(opened)["way"] != "ground" and card(opened)["beat"] == "keeper", "the shortcut %s to %s is opened by the solution of its way (%s)" % (a, b, opened))
        check(a in INTERIORS, "the shortcut %s to %s begins in a room of the keeper" % (a, b))
    return failed, total, needed


def main():
    failed, total, needed = check_cards()
    ways = {w: len([c for c in CARDS if c["way"] == w]) for w in ("ground",) + WAYS + ("loop",)}
    print("%d cards (%s), %d favours, %d rooms, %d shortcuts" % (len(CARDS), ", ".join("%s %d" % kv for kv in ways.items()), 1 + 2 * len(PAIRS), len(INTERIORS), len(SHORTCUTS)))
    if needed:
        print("rows to add to the ledger (scene/Ledger.h, keepers): " + ", ".join("%s takes %s" % n for n in needed))
    print("%d checks of the cards, %d failed" % (total, len(failed)))
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
