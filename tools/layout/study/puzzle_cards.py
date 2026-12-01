"""puzzle_cards.py - the puzzles of the map as data (docs/DESIGN.md 8): one card for each beat, held to the table of twelve years, to the body and to the plan.

A card says where a puzzle is (a place of tools/layout/study/map_graph.py), which of the three nouns it is about (a thing, a person, the lantern), what the ruin of B shows with no cause, what
to do in A, what that becomes in B (worked out here by the same rows as scene/Ledger.h, so that a card cannot say what the table does not), the first plan that fails and why (it is run through
the same rows and must come out differently), what a wrong try costs, the clue that is in B, and whether it is a moment of understanding. The checks hold the cards to the rules of the design
language (8.0): one noun to teach it and one way to deepen it, three beats and a keeper, a wrong plan that is safe, every row of the table used, every thing used a thing of the table, the
gaps and steps within what the body can do (the jump is read from config/default.ini), a lantern that holds what the card says it holds, and a way home that is worth walking.

    python tools/layout/study/puzzle_cards.py         the cards, the favours, the ways home and their checks (about a second); exit code 1 when a check fails
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_graph as mg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")

# ---- the body: the numbers of [player] in config/default.ini (the defaults are the ones of 2026-12-01), and the reach that tests/reach.h works out from them
PLAYER = {"walk_speed": 4.4, "sprint_multiplier": 1.52, "air_speed_max": 4.6, "gravity": 27.5, "fall_gravity_scale": 1.25, "jump_height": 1.5}


def read_player():
    path = os.path.join(REPO, "config", "default.ini")
    if not os.path.isfile(path):
        return False
    section = ""
    for line in open(path, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line.startswith("["):
            section = line.strip("[]").lower()
        elif section == "player" and "=" in line:
            k, v = [t.strip() for t in line.split("=", 1)]
            if k in PLAYER:
                try:
                    PLAYER[k] = float(v)
                except ValueError:
                    pass
    return True


READ_CONFIG = read_player()
EDGE_BONUS = 0.80      # tests/reach.h kEdgeBonus: the take-off after the edge adds this to the flight
LONG_JUMP_CAP = 5.0    # tests/reach.h kLongJumpCap


def jump_reach(rise=0.0):
    """The furthest that the body lands from the edge over a gap on a floor `rise` metres over the take-off (the rule of tests/reach.h)."""
    p = PLAYER
    if rise > p["jump_height"]:
        return 0.0
    up = math.sqrt(2.0 * p["jump_height"] / p["gravity"])
    down = math.sqrt(2.0 * (p["jump_height"] - rise) / (p["gravity"] * p["fall_gravity_scale"]))
    air = min(p["walk_speed"] * p["sprint_multiplier"], p["air_speed_max"])
    return min(LONG_JUMP_CAP, air * (up + down) + EDGE_BONUS)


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
# the things of the enum Stuff of scene/Ledger.h (read from it when it is there): a thing with no row is as it was ("a thing that is never touched is the same")
LEDGER_STUFF = ["OliveSeed", "FigSeed", "VineSeed", "RawTimber", "TarredTimber", "Cordage", "Canvas", "Basket", "Stone", "IronShut", "IronOpen", "BallastCrate", "Boat"]
TREES = {"OliveSeed": (2.4, 1.2, [2.4]), "FigSeed": (4.0, 0.0, [1.2, 2.3, 3.4]), "VineSeed": (6.0, 0.0, [1.2, 2.4, 3.6, 4.8, 6.0])}  # top, from, places to stand
KEEPERS = [("Gardener", "OliveSeed", SOIL | SUN | WALL), ("Gardener", "FigSeed", SOIL | SUN | WALL), ("Gardener", "VineSeed", SOIL | SUN | WALL),
           ("Carpenter", "RawTimber", ROOF), ("Carpenter", "TarredTimber", ROOF), ("Fisherman", "Boat", SUN), ("Cooper", "Basket", ROOF), ("Cooper", "RawTimber", ROOF)]
PROPOSED_KEEPERS = [("Roofer", "TarredTimber", ROOF), ("Sailmaker", "Canvas", ROOF), ("Tanner", "Canvas", ROOF)]   # rows that the pairs of the east and the north need and the ledger does not have (KI-33)
MAX_RISE = 1.2           # section 11: a step of the main path
CIRCLE = 3.5             # the radius of the circle of the lantern (DESIGN 3.2)
MARGIN = 0.3             # what the circle must hold with this much to spare


def stuffs():
    return set(LEDGER_STUFF) | {r[0] for r in RULES}


def age(stuff, sites):
    if stuff not in stuffs():
        raise ValueError("%s is not a thing of the table of twelve years (the enum Stuff of scene/Ledger.h)" % stuff)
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


def used_stuffs(c):
    out = []
    for key in ("act", "trap"):
        a = c.get(key)
        if isinstance(a, tuple) and a and a[0] in ("age", "prop", "dam"):
            out.append(a[1])
        elif isinstance(a, tuple) and a and a[0] == "entrust":
            out.append(a[1][1])
    return out


# ---- the cards
# id, way, beat, place, noun, rule | seen in B | do in A | act | becomes | trap | trap becomes | what a wrong try costs | clue in B | the moment of understanding | because twelve years ...
# place: where the act is done. act and trap are (kind, stuff, "sites", [where]) as above; None where the card has no ledger act. post: the place of the keeper who is helped (a keeper beat).
# air: crates and the barricade for a switch in the air. gap: metres of floor that the circle holds, put: where the lantern is set down (x, z, y of its glass). items: what the circle holds when
# it holds two things, boxes (x0, x1, z0, z1, y0, y1); first_put: where the player first puts it. reach: the height that a tree must give. fetch: where a thing that the act needs is found.
def C(id, way, beat, place, noun, rule, seen, do, act=None, becomes=None, trap=None, trap_becomes=None, cost="a step back", clue="", aha=None, why="", **extra):
    d = dict(verb=extra.pop("verb", "look"), id=id, way=way, beat=beat, place=place, noun=noun, rule=rule, seen=seen, do=do, act=act, becomes=becomes, trap=trap, trap_becomes=trap_becomes, cost=cost, clue=clue, aha=aha, why=why)
    d.update(extra)
    return d


# the stage of the theatre (N3): the stage floor is at y 26.4 and the stage house stands behind it
STAGE_Y = 26.4
LADDER = (18.7, 19.2, 39.4, 40.0, STAGE_Y, STAGE_Y + 2.1)         # a ladder of the fly gallery: a rise that no jump makes (2.1 m)
CATWALK = (19.2, 23.6, 39.2, 40.2, STAGE_Y + 1.9, STAGE_Y + 2.1)  # the catwalk of the fly gallery: 4.4 m of floor over the stage, more than any jump crosses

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
    C("T4", "ground", "T4", "pr", "light", "lantern", "the last 4.6 m of the pier are gone in B and its end hangs on its piles; in the circle the planks stand",
      "set the lantern down in the middle of the last stretch of the pier in A, then switch", gap=4.6, put=(-24.0, -102.0, -5.75),
      clue="a ring of warm light with a floor in it", why="the circle holds the past", verb="place"),
    C("T5", "ground", "T5", "fm", "look", "none", "the lower town opens: the lures, three ways each with its emblem, the mast", "look", clue="the three emblems: a sphere, a column, a box", why="a place to choose", verb="look"),
    C("T6", "ground", "T6", "t6", "thing", "air", "a house has fallen across the lane; its heap is a floor", "stack two crates at the barricade in A, jump from the top and switch in the air",
      ("age", "BallastCrate", ""), "heap", air=dict(stack=2, barrier=2.4), aha="in the air the past is still there to stand on", clue="the heap of the fallen house at the height of the stack",
      why="one jump can end in the other moment", verb="push"),
    C("T7", "ground", "T7", "fm", "look", "none", "the three ways open together", "choose", clue="each way has its emblem", why="three ways, any order", verb="look"),
    # ---- west: PERSON. a thing is kept by the person whose trade keeps it
    C("W1", "west", "teach", "wg", "thing", "growth", "a stair of three limbs at a terrace wall of 3.4 m, a bare planter at its foot", "plant the fig in the planter in the sun", ("age", "FigSeed", "soil sun wall"), "tree",
      clue="the planter has a gold ring in the earth", why="a seed grows where it has sun", reach=3.4, start=0.0, verb="plant"),
    C("W2", "west", "twist", "sc", "thing", "keeping", "the scaffold under the shed roof stands; the one in the open is a stain", "lay the raw plank on the sheltered scaffold", ("age", "RawTimber", "roof"), "stands",
      ("age", "RawTimber", ""), "gone", "the plank is gone and a new one is on the cart", "black beams and the covered scaffold stand", "what lasts is covered or black, and what is raw in the open is a stain",
      "raw timber rots in the open and keeps under a roof", cost_kind="returned", verb="lay"),
    C("W3", "west", "test", "mh", "person", "keeper", "a vine on the wall behind the market hall, footholds every 1.2 m", "give the vine seed to the gardener", ("entrust", ("Gardener", "VineSeed"), "", "mh"), "tree",
      ("age", "VineSeed", "soil sun", "mh"), "tangle", "the tangle is a wall of leaves: the seed is gone and a second bag lies on the bench", "the vine is a ladder to the top of the wall",
      "the person who keeps it puts it where it grows", "a gardener plants in his own walled garden", reach=5.0, start=0.0, cost_kind="returned", verb="give"),
    C("W4", "west", "keeper", "wb", "person", "favour", "the signal house is shut behind its scaffolds and the hook of the weather glass on its wall is empty",
      "fetch the weather glass from the carpenters' bench at the scaffold of the market hall and hang it on its hook in the signal house",
      post="wb", fetch="sc", carry="the weather glass", clue="the warden at his post, lit and manned, and the glass on its hook", why="the trouble that kept him from his instrument is gone", verb="hang"),
    # ---- east: THING. water carries weight, and what it carries is what it leaves
    C("E1", "east", "teach", "ef", "thing", "rust", "a heap of stone in the dry bed of the canal: a step", "push the ballast crate into the canal in A", ("age", "BallastCrate", ""), "heap", step=1.2,
      clue="a faint glow on the heap", why="a crate is timber and stone: the timber rots and the stone stays", verb="push"),
    C("E2", "east", "twist", "ml", "thing", "keeping", "a black plank between two roofs stands; a pale one beside it is a stub", "lay the tarred plank, not the pale one", ("age", "TarredTimber", ""), "stands",
      ("age", "RawTimber", ""), "gone", "the plank falls in the mill race: a step back to the cart", "the black plank stands and the pale one is gone", "tar keeps timber", "tar keeps timber out in the weather", verb="lay"),
    C("E3", "east", "test", "l3", "thing", "silt", "the wicket at the far end of the third lock stands 1.4 m over its dry bed and nothing leads up to it", "dam the third lock with ballast crates",
      ("dam", "BallastCrate", ""), "silt bank", ("dam", "RawTimber", ""), "dry bed", "the dam of boards is gone and the chamber is a dry bed with no step", "the bank of silt behind the dam is the step to the wicket",
      "a dam of timber leaves a bed and a dam of stone leaves a bank", "water leaves silt behind what holds it", step=1.2, verb="dam"),
    C("E4", "east", "keeper", "wt", "thing", "rust", "the valve wheel at the foot of the water tower is rusted shut and the third lock below it is a dry bed with the ribs of the barge in it",
      "turn the valve wheel at the foot of the water tower in A so that the third lock fills and the barge floats off", ("age", "IronShut", ""), "stuck shut",
      post="wt", clue="the tide board of the water tower reads true", why="iron stays as it was left", verb="turn"),
    # ---- north: LIGHT. a circle is a piece of the past that can be put down anywhere
    C("N1", "north", "teach", "gh", "thing", "air", "a loading door above the gatehouse balcony; under it the heap of a crate", "push the crate under the balcony in A, jump and switch in the air", ("age", "BallastCrate", ""), "heap",
      air=dict(stack=1, barrier=1.2), clue="the heap under the balcony", why="the stone of a crate stays", verb="push"),
    C("N2", "north", "twist", "uh", "thing", "prop", "a stone lintel lies across the lane under the side arch", "lay a slab of stone under the lintel in A to hold it up", ("prop", "Stone", ""), "load stands",
      ("prop", "RawTimber", ""), "load fallen", "the lintel lies across the lane: back to A", "a stone slab under the lintel", "a thing held up by timber falls and one held up by stone stands",
      "timber props rot and stone props stand", verb="lay"),
    C("N3", "north", "test", "th", "light", "lantern", "the stage house has lost its roof: the ladder up to the fly gallery and the catwalk over the stage are stubs, and the way over the back wall to the gatehouse is above them",
      "put the lantern down on the stage in A at the one place that holds both the ladder and the catwalk", items=(("the ladder of the fly gallery", LADDER), ("the catwalk of the fly gallery", CATWALK)),
      put=(21.2, 39.8, STAGE_Y + 0.9), first_put=(19.6, 39.8, STAGE_Y + 0.9),
      trap="the lantern at the foot of the ladder: the catwalk is out of the circle", trap_becomes="open", cost="a step back: Tab, take the lantern, put it again",
      aha="the circle is a piece of the past that can be put down where it is needed", clue="the circle of the lens, with a floor at each end", why="raw timber under no roof is gone, and the circle keeps the past", verb="place"),
    C("N4", "north", "keeper", "cs", "light", "favour", "the awning still hangs across the watch captain's view, and the last stretch of the cliff stair under his post is gone",
      "turn the winch of the awning's cable at the cliff stair in A, and put the lantern down on the last stretch of the stair", ("age", "IronOpen", ""), "stuck open", gap=4.6, put=(7.0, 74.0, 38.0),
      post="wpo", clue="the watch captain at his post, lit and manned", why="iron stays as it was left", verb="turn"),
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
DISTRICT = {"west": "W", "east": "E", "north": "N"}
OWN_NOUN = {"west": "person", "east": "thing", "north": "light"}
OWN_VERB = {"west": "entrust", "east": "dam", "north": "lantern"}     # the act that only this way asks for (T4 teaches the lantern)
RULE_FAMILIES = {"growth", "rot", "keeping", "rust", "prop", "silt", "sea", "keeper"}
CARD_FAMILY = {"growth": "growth", "keeping": "keeping", "rust": "rust", "prop": "prop", "silt": "silt", "keeper": "keeper", "rot": "rot"}

# ---- the favours: seven in all: the woman of the lit window and three pairs. A pair wants one resource, and a household may have it from one hand only
FAVOURS = [
    ("F0", "ground", "the woman of the lit window", "Gardener", "ov", "OliveSeed", "person"),
]
PAIRS = [
    # district, the resource, (place, trade, what the household gives), (place, trade, what it gives): one gives a place, one a person
    ("west", "RawTimber", ("mh", "Carpenter", "place", "a dry shed: its roof is a shelter for the rest of the way"), ("wg", "Cooper", "person", "a cellar with a lit window")),
    ("east", "TarredTimber", ("l1", "Roofer", "place", "a footbridge over the first lock that stands in B"), ("l4", "Carpenter", "person", "a lit window over the fourth lock")),
    ("north", "Canvas", ("th", "Sailmaker", "place", "an awning that shelters the top row"), ("tn", "Tanner", "person", "a lit window in the tannery")),
]
# ---- the rooms to enter: six (7.9). (name, what it is for, what it holds, the one spare thing that lies in it: the second copy of what the pair of its district wants)
INTERIORS = {
    "wb": ("signal house", "shortcut", "the stair down inside the signal house, from the warden's post to the west exit; a bundle of boards that the carpenters left on its landing", "RawTimber"),
    "wt": ("water tower", "shortcut", "the pipe stair of the water tower, down to the freed barge that carries the traveller through the four locks; a keg of tarred planks at its foot", "TarredTimber"),
    "wpo": ("watch room", "shortcut", "the dark passage under the post, lit only by the lantern, down to the garden terrace; the sailmaker's roll of canvas in a niche", "Canvas"),
    "dg": ("customs house", "teaching", "the ledger of the last fair: what he stamps in A is the mark in B (T3)", None),
    "ww": ("weaver's room", "story", "the loom: the cloth in A is the rag in B", None),
    "cl": ("cooper's room", "favour", "the barrels and the cellar of the cooper (the pair of the west)", None),
}
# ---- the ways home (7.4): from, to, the building that has been seen from afar all along and is walked through, the card whose solution opens it, how it is travelled (a walk at the speed of the body, or a ride)
SHORTCUTS = [
    ("wb", "gW", "wb", "W4", "walk"),      # the signal house: the beacon of the west
    ("wt", "l1", "wt", "E4", "ride"),      # the water tower and the barge under it: the beacon of the east
    ("wpo", "gt", "wpo", "N4", "walk"),    # the watch post: seen from every reveal
]
POST = {"west": "wb", "east": "wt", "north": "wpo"}
BEACONS = {"wb": "the signal house with the scaffolds", "wt": "the water tower with the barge under it", "wpo": "the watch post on the cliff, with the great awning across its view"}
WALK_SPEED = 4.4
RIDE_SPEED = 7.5
WAY_HOME_SECONDS = 20.0         # the way itself
WAY_HOME_SAVES = 0.40           # a way home saves this much of the walk back, or
WAY_HOME_SAVES_WITH_GIFT = 0.10  # it holds the second copy of what the pair of its district wants and saves this much


def card(id):
    return next(c for c in CARDS if c["id"] == id)


def rows_of_the_header():
    """The rows, the trees, the keepers and the things of src/scene/Ledger.h, read from the C++ (None when the file is not there: the study runs alone too)."""
    path = os.path.join(REPO, "src", "scene", "Ledger.h")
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
    enum = re.search(r"enum class Stuff[^{]*\{(.*?)\};", text, re.S)
    things = []
    if enum:
        for line in enum.group(1).split("\n"):
            m = re.match(r"\s*(\w+)\s*,", line)
            if m and m.group(1) != "Count":
                things.append(m.group(1))
    return rules, keepers, trees, things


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


def descent_m(a, b):
    """The metres of walking from a to b: up counts 1.5 for each metre of height and down 0.5 (a walk home is mostly down; mg.length counts both ways as up)."""
    xa, za, ya = mg.place(a)
    xb, zb, yb = mg.place(b)
    dy = yb - ya
    return math.hypot(xa - xb, za - zb) + (1.5 * dy if dy > 0 else -0.5 * dy)


def _dist_from(src, skip):
    import heapq
    edges = [e for e in mg.EDGES if e[2] not in ("link", "bonly", "aonly", "lift") and (e[0], e[1]) != skip]
    adj = {}
    for x, y, k, m, one in edges:
        adj.setdefault(x, []).append((y, descent_m(x, y)))
        if not one:
            adj.setdefault(y, []).append((x, descent_m(y, x)))
    dist, queue = {src: 0.0}, [(0.0, src)]
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist.get(u, 1e18):
            continue
        for v, w in adj.get(u, []):
            if d + w < dist.get(v, 1e18):
                dist[v] = d + w
                heapq.heappush(queue, (d + w, v))
    return dist


def way_home(sc):
    """(the seconds of the way itself, the seconds of the whole way home, the seconds of the walk back without it, the part that it saves) of a shortcut of SHORTCUTS. The walk back is the walk
    from the keeper's post to the fish market over the plan without this way home (the other one-way drops of the plan count, the ways that open when a way is finished do not)."""
    a, b, through, opened, mode = sc
    without = _dist_from(a, (a, b)).get("fm")
    edge = descent_m(a, b)
    rest = _dist_from(b, (a, b)).get("fm")
    t_edge = edge / (RIDE_SPEED if mode == "ride" else WALK_SPEED)
    t_all = t_edge + rest / WALK_SPEED
    t_without = without / WALK_SPEED
    return t_edge, t_all, t_without, 1.0 - t_all / t_without


def box_corners(bx):
    x0, x1, z0, z1, y0, y1 = bx
    return [(x, z, y) for x in (x0, x1) for z in (z0, z1) for y in (y0, y1)]


def far_corner(point, bx):
    return max(math.dist(point, c) for c in box_corners(bx))


def check_cards():
    failed, total = [], 0

    def check(ok, what):
        nonlocal total
        total += 1
        if not ok:
            failed.append(what)

    header = rows_of_the_header()
    if header is not None:
        rules, keepers, trees, things = header
        check(rules == RULES, "the rows of the table here are the rows of scene/Ledger.h (%d rows)" % len(rules))
        check(keepers == KEEPERS, "the keepers here are the keepers of scene/Ledger.h (%d)" % len(keepers))
        check(trees == TREES, "the trees here are the trees of scene/Ledger.h (%d)" % len(trees))
        check(things == LEDGER_STUFF, "the things here are the enum Stuff of scene/Ledger.h (%d)" % len(things))
    ids = [c["id"] for c in CARDS]
    check(len(ids) == len(set(ids)), "every card has its own id")
    check(all(c["place"] in mg.NODES for c in CARDS), "every card is at a place of the plan")
    check(all(c["noun"] in ("look", "thing", "person", "light") for c in CARDS), "every card has a noun")
    check(all(c["why"] and c["seen"] and c["do"] for c in CARDS), "every card says what is seen, what is done and why")
    # every thing that a card acts on is a thing of the table (a thing that the table lacks is a row to add, KI-33)
    unknown = sorted({s for c in CARDS for s in used_stuffs(c) if s not in stuffs()})
    check(not unknown, "every thing that a card acts on is a thing of the table of twelve years (%s)" % (", ".join(unknown) or "all"))
    # the shape of the ground and of the three ways
    check([c["beat"] for c in CARDS if c["way"] == "ground"] == ["T%d" % k for k in range(8)], "the teaching ground has the stations T0 to T7 in order")
    dist = along_the_way("fm")
    for way in WAYS:
        beats = [c["beat"] for c in CARDS if c["way"] == way]
        check(beats == ["teach", "twist", "test", "keeper"], "%s has three beats and a keeper in order (%s)" % (way, " ".join(beats)))
        cs = [c for c in CARDS if c["way"] == way]
        check(all(mg.NODES[c["place"]][1] == DISTRICT[way] for c in cs), "%s: every beat is in its own district" % way)
        check(len({c["place"] for c in cs}) == 4, "%s: the four acts are at four places (no place has two puzzles)" % way)
        check(all(c.get("post", c["place"]) in mg.NODES and mg.NODES[c.get("post", c["place"])][1] == DISTRICT[way] for c in cs), "%s: the post of the keeper is in the district" % way)
        keeper = max(cs, key=lambda c: dist.get(c.get("post", c["place"]), 0))
        check(keeper["beat"] == "keeper", "%s: the keeper's post is the farthest of the four from the fish market" % way)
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
        if any(x not in stuffs() for x in used_stuffs(c)):
            continue                                     # a thing that the table does not have is reported above, once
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
        if any(x not in stuffs() for x in used_stuffs(c)):
            continue
        if c["rule"] in CARD_FAMILY:
            used.add(CARD_FAMILY[c["rule"]])
        if c["trap"] and isinstance(c["trap"], tuple) and outcome(c["trap"], c["place"]) == "nothing" and mg.NODES[c["trap"][3] if len(c["trap"]) > 3 else c["place"]][4] < SEA_REACH:
            used.add("sea")
    check(RULE_FAMILIES <= used, "every row of the table is asked at least once (%s)" % (", ".join(sorted(RULE_FAMILIES - used)) or "all"))
    # the body: steps, trees, the air, and the gaps that the lantern holds (a gap that a jump crosses is not a puzzle)
    reach = jump_reach(0.0)
    for c in CARDS:
        if c.get("reach") is not None:
            top, frm, stands = TREES[c["act"][1] if c["act"][0] == "age" else c["act"][1][1]]
            rises = [b - a for a, b in zip([frm] + stands, stands)]
            check(max(rises) <= MAX_RISE + 1e-9 and frm <= c.get("start", 0.0) + 1e-9 and stands[-1] >= c["reach"] - 0.05, "%s: the tree gives %.1f m in steps of at most %.1f m" % (c["id"], c["reach"], MAX_RISE))
        if c.get("step") is not None:
            check(c["step"] <= MAX_RISE, "%s: a step of %.1f m is within the limit" % (c["id"], c["step"]))
        if c.get("air"):
            a = c["air"]
            check(a["stack"] * MAX_RISE >= a["barrier"] - 0.05 and MAX_RISE <= PLAYER["jump_height"], "%s: %d crate(s) of 1.2 m reach the barricade of %.1f m, and the jump (%.1f m) is more than a crate" % (c["id"], a["stack"], a["barrier"], PLAYER["jump_height"]))
        if c.get("gap") is not None:
            g = c["gap"]
            check(g >= reach + 0.5, "%s: a gap of %.1f m is more than the sprint jump crosses (%.2f m) by half a metre, so that the lantern is needed" % (c["id"], g, reach))
            check(g <= 2 * CIRCLE - 2.0, "%s: a gap of %.1f m is held by one circle with a metre to spare at each end" % (c["id"], g))
        if c.get("items"):
            put = c["put"]
            for name, bx in c["items"]:
                far = far_corner(put, bx)
                check(far <= CIRCLE - MARGIN, "%s: the circle at its place holds the whole of %s (its farthest corner is %.2f m from the lantern, at most %.1f m)" % (c["id"], name, far, CIRCLE - MARGIN))
            (n0, b0), (n1, b1) = c["items"]
            rise0 = b0[5] - b0[4]
            span1 = max(b1[1] - b1[0], b1[3] - b1[2])
            check(rise0 >= PLAYER["jump_height"] + 0.2, "%s: %s rises %.1f m, more than the jump (%.1f m)" % (c["id"], n0, rise0, PLAYER["jump_height"]))
            check(span1 >= reach + 0.2, "%s: %s is %.1f m of floor, more than the sprint jump crosses (%.2f m)" % (c["id"], n1, span1, reach))
            first = c["first_put"]
            check(far_corner(first, b1) > CIRCLE or far_corner(first, b0) > CIRCLE, "%s: the circle at the first place (the foot of the ladder) does not hold both: the first plan fails" % c["id"])
            check(all(b[4] >= c["put"][2] - 1.0 - 1e-9 for _, b in c["items"]), "%s: the lantern stands on the floor under what it holds" % c["id"])
    check(sum(1 for c in CARDS if c.get("items")) == 1 and all(c["way"] == "north" for c in CARDS if c.get("items")), "one circle for two things is asked once, in the north (DESIGN 3.2)")
    # the carried thing of a keeper beat is found near its place
    for c in CARDS:
        if c.get("fetch"):
            d = math.hypot(mg.place(c["fetch"])[0] - mg.place(c["place"])[0], mg.place(c["fetch"])[1] - mg.place(c["place"])[1])
            check(d <= 40.0 and mg.NODES[c["fetch"]][1] == mg.NODES[c["place"]][1], "%s: %s is found at %s, %.0f m from where it is hung (at most 40 m, in the same district)" % (c["id"], c["carry"], mg.NODES[c["fetch"]][0], d))
    # the loops each have a card at their own place
    for name, cycle, row, rule in mg.LOOPS:
        cs = [c for c in CARDS if c.get("loop") == name]
        check(len(cs) == 1 and cs[0]["place"] in cycle, "%s has one card, at a place of the loop" % name)
    # the favours: seven, and each pair is one resource asked by two hands
    table = KEEPERS
    check(len(FAVOURS) + 2 * len(PAIRS) == 7, "seven favours: the woman of the lit window and three pairs (%d)" % (len(FAVOURS) + 2 * len(PAIRS)))
    for district, resource, a, b in PAIRS:
        check(all(p[0] in mg.NODES and mg.NODES[p[0]][1] == DISTRICT[district] for p in (a, b)), "the pair of the %s is in the %s" % (district, district))
        check({a[2], b[2]} == {"place", "person"}, "the pair of the %s gives one place and one person (they cannot be ranked)" % district)
        for p in (a, b):
            has = any(t == p[1] and s == resource for t, s, _ in table)
            proposed = any(t == p[1] and s == resource for t, s, _ in PROPOSED_KEEPERS)
            check(has or proposed, "%s takes %s (%s)" % (p[1], resource, "in the table" if has else "a row to add to the ledger"))
        check(resource in stuffs(), "%s is a thing of the table" % resource)
        room = INTERIORS[POST[district]]
        check(room[3] == resource, "the second copy of %s lies in the room of the way home of the %s (%s): the first is used by the puzzle, the second can be given to one household only" % (resource, district, room[0]))
    needed = [(t, s) for _, res, a, b in PAIRS for t, s in ((a[1], res), (b[1], res)) if not any(t == tt and s == ss for tt, ss, _ in table)]
    check(all(p[4] in mg.NODES for p in FAVOURS), "the woman of the lit window is at a place of the plan")
    # the rooms and the ways home
    check(len(INTERIORS) == 6 and all(k in mg.NODES for k in INTERIORS), "six rooms to enter, all at places of the plan")
    check(sum(1 for v in INTERIORS.values() if v[1] == "shortcut") == 3 and sum(1 for v in INTERIORS.values() if v[1] == "teaching") >= 1, "three rooms are the way home of a keeper and one teaches")
    report = []
    for sc in SHORTCUTS:
        a, b, through, opened, mode = sc
        edge = [e for e in mg.EDGES if e[0] == a and e[1] == b]
        check(len(edge) == 1 and edge[0][4] == 1 and edge[0][2] == "drop", "the way home %s to %s is a one-way drop of the plan" % (a, b))
        t_edge, t_all, t_without, saves = way_home(sc)
        gift = INTERIORS[a][3] is not None
        report.append((a, b, mode, t_edge, t_all, t_without, saves, gift))
        check(t_edge <= WAY_HOME_SECONDS + 0.05, "the way home %s to %s takes %.1f s (%s), at most %.0f s" % (a, b, t_edge, mode, WAY_HOME_SECONDS))
        check(saves >= WAY_HOME_SAVES or (gift and saves >= WAY_HOME_SAVES_WITH_GIFT),
              "the way home %s to %s is worth taking: the way back to the fish market is %.0f s and with it %.0f s (it saves %.0f%%; at least %.0f%%, or %.0f%% with a gift in the room)" %
              (a, b, t_without, t_all, 100 * saves, 100 * WAY_HOME_SAVES, 100 * WAY_HOME_SAVES_WITH_GIFT))
        check(through in BEACONS, "the way home %s to %s goes through a building that is seen from afar (%s)" % (a, b, BEACONS.get(through, through)))
        check(card(opened)["way"] != "ground" and card(opened)["beat"] == "keeper" and card(opened).get("post", card(opened)["place"]) == a, "the way home %s to %s is opened by the solution of its way (%s)" % (a, b, opened))
        check(a in INTERIORS and INTERIORS[a][1] == "shortcut", "the way home %s to %s begins in a room of the keeper" % (a, b))
    check({s[0] for s in SHORTCUTS} == {"wb", "wt", "wpo"}, "every keeper has a way home")
    return failed, total, needed, report


def main():
    failed, total, needed, report = check_cards()
    ways = {w: len([c for c in CARDS if c["way"] == w]) for w in ("ground",) + WAYS + ("loop",)}
    print("%d cards (%s), %d favours, %d rooms, %d ways home; the body: jump %.1f m, the sprint jump crosses %.2f m (%s)" %
          (len(CARDS), ", ".join("%s %d" % kv for kv in ways.items()), 1 + 2 * len(PAIRS), len(INTERIORS), len(SHORTCUTS), PLAYER["jump_height"], jump_reach(0.0), "config/default.ini" if READ_CONFIG else "the defaults"))
    for a, b, mode, t_edge, t_all, t_without, saves, gift in report:
        print("  way home %-3s -> %-3s %-4s %4.1f s, the whole way back %3.0f s (without it %3.0f s): saves %3.0f%%%s" % (a, b, mode, t_edge, t_all, t_without, 100 * saves, ", a gift in the room" if gift else ""))
    if needed:
        print("rows to add to the ledger (scene/Ledger.h, keepers): " + ", ".join("%s takes %s" % n for n in needed))
    print("%d checks of the cards, %d failed" % (total, len(failed)))
    for f in failed:
        print("  FAIL:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
