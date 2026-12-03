"""island_spec.py - the island of docs/DESIGN.md 7 and the questions of 8 as data (DESIGN 12, step 1), and the harbour of slice a.

Only names and numbers live here; the checks and the pictures are in island_paper.py (`python tools/dlmap.py island`). Every number of the
island is set in this file and nowhere else. The data follows the design as written; where the design says two things that disagree, the
reading taken is named in READINGS, and where the design fails one of its own rules of 7.9 the rule is named in UNDER_REVIEW: the check
reports it as a finding for the author instead of failing, until the author rules on it.

Axes as in the game: x east, z north, y up, metres; the sea is at y = 0. The rock is one dome (`ground`); a place of the plan is given by
the bearing at which it stands (degrees from east toward north, so -90 is south) and its height, and the dome gives its distance from the
middle. So a place cannot float or sink, and the spiral is a road whose bearing turns as it climbs.
"""
import math

# ------------------------------------------------------------------------------------------------------------------------------- the rock
HALF_X, HALF_Z = 95.0, 75.0      # the island is about 190 m by 150 m (DESIGN 7.1)
PEAK = 42.0                      # the summit
DOME = 1.25                      # ground = PEAK * (1 - e ** DOME), e = 0 at the middle and 1 at the shore: gentle on top, steep at the shore
LIGHTHOUSE_TOP = 60.0            # the lamp room of the lighthouse
GALLERY = 15.0                   # the gallery over the ground of the lighthouse: the eye of reveal 4


def ground(x, z):
    """The height of the rock at (x, z): the dome, and the sea bed below 0 beyond the shore."""
    e = math.hypot(x / HALF_X, z / HALF_Z)
    if e >= 1.0:
        return -20.0 * (e - 1.0)
    return PEAK * (1.0 - e ** DOME)


def at(bearing, y, out=0.0):
    """(x, z, y) of a place at `bearing` and height `y` on the dome; `out` > 0 puts it that far (in e) beyond the ground, over the water."""
    e = (1.0 - min(max(y, 0.0), PEAK) / PEAK) ** (1.0 / DOME) + out
    b = math.radians(bearing)
    return (HALF_X * e * math.cos(b), HALF_Z * e * math.sin(b), y)


# ------------------------------------------------------------------------------------------------------------------------------- levels and places
LEVELS = {                       # name: (lowest, highest ground, side) (DESIGN 7.2)
    "harbour": (0.0, 4.0, "south"),
    "market": (6.0, 14.0, "east"),
    "lanes": (16.0, 24.0, "north"),
    "church": (26.0, 32.0, "west"),
    "summit": (36.0, 42.0, "middle"),
}

# id: (name, level, bearing, height, out) (DESIGN 7.3). The road climbs counter-clockwise: south, east, north, west, and up to the middle.
PLACES = {
    "H1": ("the quay (start)", "harbour", -90, 1.0, 0.0),
    "H2": ("the sea gate and the lock keeper's hut", "harbour", -129, 1.0, 0.24),
    "H3": ("the harbour office", "harbour", -88, 1.0, 0.0),
    "H4": ("the pier end", "harbour", -88, 1.0, 0.16),
    "H5": ("the slipway", "harbour", -78, 1.0, 0.0),
    "H6": ("the warehouse lane", "harbour", -54, 4.0, 0.0),
    "K1": ("the Alba's berth", "harbour", -137, 0.8, 0.22),
    "M1": ("the head of the sea stair", "market", -84, 8.0, 0.0),
    "M2": ("the market square", "market", -30, 8.0, 0.0),
    "M3": ("the market hall", "market", -12, 10.0, 0.0),
    "M4": ("the stall stair", "market", 6, 12.0, 0.0),
    "M5": ("the east bend", "market", 24, 14.0, 0.0),
    "L1": ("the north lane", "lanes", 50, 17.0, 0.0),
    "L2": ("the keeper's house", "lanes", 76, 19.0, 0.0),
    "L3": ("the well court", "lanes", 98, 21.0, 0.0),
    "L4": ("the washing-line passage", "lanes", 120, 22.0, 0.0),
    "L5": ("the terrace garden", "lanes", 142, 24.0, 0.0),
    "C1": ("the church square", "church", 166, 27.0, 0.0),
    "C2": ("the church and crypt", "church", 194, 29.0, 0.0),
    "C3": ("the bell tower", "church", 150, 29.0, 0.0),
    "C4": ("the bell stair and crawl space", "church", 128, 27.0, 0.0),
    "C5": ("the west balcony", "church", 236, 32.0, 0.0),
    "S1": ("the lighthouse", "summit", 300, 42.0, 0.0),
}
START, START_MOMENT, GOAL = "H1", "B", "S1"
RESULT_PLACES = ("K1",)          # places that exist only when a question is answered

# ------------------------------------------------------------------------------------------------------------------------------- ways
# (a, b, kind, moments, one way, needs). needs: None, an act ("T2", "Q1".."Q4"), or "lantern" (held by the circle of A).
ROAD = ["H1", "H5", "H6", "M2", "M3", "M4", "M5", "L1", "L2", "L3", "L4", "L5", "C1", "C2", "C5", "S1"]
WAYS = [
    ("H1", "H5", "road", "AB", False, None),
    ("H5", "H6", "road", "AB", False, None),
    ("H6", "M2", "road", "AB", False, None),
    ("M2", "M3", "road", "AB", False, None),
    ("M3", "M4", "road", "AB", False, None),
    ("M4", "M5", "road", "AB", False, None),
    ("M5", "L1", "road", "AB", False, None),
    ("L1", "L2", "road", "AB", False, None),
    ("L2", "L3", "road", "AB", False, None),
    ("L3", "L4", "road", "A", False, None),          # a fallen house at the east end of the passage in B
    ("L4", "L5", "road", "B", False, None),          # nets hung to dry at the west end in A
    ("L5", "C1", "road", "AB", False, None),
    ("C1", "C2", "road", "AB", False, None),
    ("C2", "C5", "road", "AB", False, None),
    ("C5", "S1", "road", "AB", False, None),
    ("H1", "M1", "stair", "AB", False, None),        # the sea stair
    ("M1", "M2", "stair", "AB", False, None),
    ("H1", "H2", "quay", "A", False, None),          # the heap of wreck across the quay in B (READINGS: heap)
    ("H1", "H3", "quay", "AB", False, None),
    ("H3", "H4", "quay", "A", False, None),          # the pier
    ("H3", "H4", "quay", "B", False, "lantern"),     # the last 4.6 m gone in B; the lantern set down in A holds them (T3)
    ("M4", "L1", "stair", "A", False, None),         # the stall stair
    ("M4", "L1", "stair", "B", False, "Q2"),
    ("M1", "H5", "short", "B", True, None),          # a slide of rubble, one way down
    ("L5", "C1", "short", "A", False, None),         # the timber ladder up the terrace wall
    ("L3", "C4", "short", "B", False, None),         # the fallen house: a ramp of rubble up to the bell stair
    ("C4", "C3", "stair", "AB", False, None),        # the bell stair
    ("H2", "K1", "quay", "B", False, "Q1"),          # through the gate, rusted open after Q1 (READINGS: berth)
    ("K1", "C2", "stair", "B", False, "Q1"),         # the deck of the Alba, then the sea cave stair up to the crypt
]

# Why a way of one moment is missing in the other (DESIGN 7.4): (a, b, moment it is missing in, cause, what).
CAUSES_A = ("gate", "nets", "fair", "tide")
CAUSES_B = ("wreck", "fallen", "buried", "rotted", "gone", "rusted")
WHY = [
    ("L3", "L4", "B", "fallen", "a fallen house across the east end of the passage"),
    ("L4", "L5", "A", "nets", "nets hung to dry across the west end"),
    ("H1", "H2", "B", "wreck", "the heap of wreck across the quay"),
    ("H3", "H4", "B", "gone", "the last 4.6 m of the pier are gone"),
    ("M4", "L1", "B", "buried", "the stall stair buried under its fallen lintel"),
    ("M1", "H5", "A", "fallen", "the slide is the rubble of houses that fell in the storm"),
    ("L5", "C1", "B", "rotted", "the timber ladder rotted"),
    ("L3", "C4", "A", "fallen", "the ramp is the rubble of the fallen house"),
    ("H2", "K1", "A", "gate", "the sea gate shut for the night"),
    ("H2", "K1", "B", "rusted", "the gate rusted shut, unless the lock keeper opened it (Q1)"),
    ("K1", "C2", "A", "tide", "the high tide over the sea cave"),
]
REFUSED = {"H4": "B", "K1": "A"}                 # a switch into water is refused (DESIGN 3.1)
CAUSEWAY_END = {"A": "tide", "B": "gone"}        # the causeway is walked only to its first bend (DESIGN 7.9)

# ------------------------------------------------------------------------------------------------------------------------------- acts and clues
# act: (place, moment, (place, moment) where what is given is taken, or None)
ACTS = {
    "T2": ("H5", "A", None),                     # the ballast crate pushed into the shallows (8.1)
    "Q1": ("H2", "A", ("H3", "A")),              # the crew list from the office desk to the lock keeper
    "Q2": ("M4", "A", None),                     # a stone block from the mason's pile under the lintel
    "Q3": ("C3", "A", ("C1", "A")),              # the rope from the bunting post to the ringer
    "Q4": ("C4", "A", None),                     # the finale: the lantern given to the child at the crates
}
QUESTIONS = ("Q1", "Q2", "Q3", "Q4")
OPENS_A_WAY = ("Q1", "Q2")
# (question, place, moments, free | reward, needs, what) (DESIGN 8.2 to 8.5)
CLUES = [
    ("Q1", "H2", "B", "free", None, "the lock keeper's diary"),
    ("Q1", "H3", "B", "free", "T2", "the office copy of the crew list, by the upper door"),
    ("Q1", "H4", "B", "free", "lantern", "the carving on the last bollard"),
    ("Q1", "H1", "A", "free", None, "the lock keeper on the quay: orders from above"),
    ("Q2", "M4", "B", "free", None, "the stub of the timber prop under the lintel"),
    ("Q2", "M3", "B", "free", None, "the arch of the market hall on its stone pier"),
    ("Q2", "M4", "A", "free", None, "the mason: timber until the fair is over"),
    ("Q2", "H5", "AB", "free", None, "pale stubs and black piles: what lasts"),
    ("Q3", "C1", "B", "free", None, "the tarred rope among the rags of the bunting"),
    ("Q3", "C3", "B", "free", None, "the ringer's tally"),
    ("Q3", "C1", "A", "free", None, "the note of the fair on the bunting post"),
    ("Q3", "C3", "A", "free", None, "the ringer: the rope lent to the fair"),
    ("Q4", "S1", "B", "free", None, "the keeper's log"),
    ("Q4", "C4", "B", "free", "lantern", "the crawl space"),
    ("Q4", "L2", "A", "free", None, "the child's room: the chalk map"),
    ("Q4", "M2", "A", "free", None, "the keeper searching for his child"),
    ("Q4", "C4", "A", "free", None, "the child's paper lantern, gone out"),
    ("Q4", "K1", "B", "reward", "Q1", "the Alba's log on her deck"),
]

# ------------------------------------------------------------------------------------------------------------------------------- sizes against the body
HEAP_HEIGHT = 2.4                # the heap of wreck across the quay: not jumped
PIER_GAP = 4.6                   # DESIGN 8.1
OFFICE_DOOR = 2.4                # the sill of the upper door of the office over the slipway in B
CRATE_STONE = 1.2                # the stone of the ballast crate in B
ROAD_LENGTH = (330.0, 430.0)     # DESIGN 7.3: about 380 m
ROAD_GAP = 40.0                  # DESIGN 7.9
ROAD_SLOPE = 24.0                # DESIGN 11
STAIR_SLOPE = 32.0
SHORT_LENGTH = 80.0              # the sea cave stair climbs inside the rock

# ------------------------------------------------------------------------------------------------------------------------------- slice a: the harbour
# Local metres of the harbour, x east, z north, y up, around the quay; HARBOUR_ORIGIN puts them on the island. Drawn in A and B by
# island_paper.py (draw_harbour) for the author before the generator builds them.
HARBOUR_ORIGIN = at(-98, 1.0)[:2]
QUAY_Y = 1.0                     # the paving of the quay over the sea
QUAY = (-62.0, 48.0, -6.0, 4.0)  # x0 (the east jamb of the gate), x1, z0 (the edge over the water), z1 (the foot of the rock and the houses);
                                 # west of x = -40 the quay is built out over the water, where the shore of the rock turns north
INNER = (-80.0, -62.0, 2.0, 22.0)    # the inner harbour: the cove between the west end of the quay and the rock, its mouth on the south side
GATE_X = -62.0                   # the sea gate across the mouth of the cove; the lock keeper's hut on its east jamb, on the quay
HEAP = (-30.0, -25.0)            # x0, x1 of the heap of wreck across the quay in B: from the water to the foot of the rock
WRECK = (-71.0, -4.0)            # the mast of the Alba out of the water just outside the gate (x, z)
WRECK_MAST = 8.0                 # metres of mast over the water
START_AT = (14.0, -3.0)          # the body at the start; the first frame looks west-north-west along the quay (T0)
SEA_STAIR_X = 6.0                # the foot of the sea stair, beside the start, climbing north to M1
OFFICE = (20.0, 28.0, -6.0, 2.0) # x0, x1, z0, z1 of the harbour office, built out to the edge of the quay; its door faces the quay (north),
                                 # its upper door the slipway (east)
PIER = (23.0, 25.0, -32.0)       # x0, x1 of the pier and the z of its end, running south from the office
SLIPWAY = (28.0, 35.0, -16.0, 2.0)   # x0, x1, z0 (deep water), z1 (the head, on the quay): the crate of ballast on its head in A
SHALLOWS_Z = -4.0                # where the crate stops in the shallows, beside the upper door of the office
WAREHOUSE_LANE = (38.0, 48.0)    # where the road leaves the quay eastward and climbs

# ------------------------------------------------------------------------------------------------------------------------------- reveals and dead ends
EYE = 1.6
EYE_OVER = {"S1": GALLERY}


def _thing(bearing, y, out=0.0, top=0.0):
    x, z, _ = at(bearing, y, out)
    return (x, z, y + top)


THINGS = {
    "lighthouse": _thing(300, 42.0, 0.0, LIGHTHOUSE_TOP - 42.0),
    "wreck": (HARBOUR_ORIGIN[0] + WRECK[0], HARBOUR_ORIGIN[1] + WRECK[1], WRECK_MAST),
    "heap": (HARBOUR_ORIGIN[0] + (HEAP[0] + HEAP[1]) / 2, HARBOUR_ORIGIN[1] + (QUAY[2] + QUAY[3]) / 2, QUAY_Y + HEAP_HEIGHT),
    "harbour": _thing(-96, 0.0, 0.08, 0.0),
    "open sea north": (0.0, HALF_Z * 1.6, 0.0),
    "market": _thing(-20, 9.0, 0.0, 2.0),
    "bell tower": _thing(150, 29.0, 0.0, 22.0),
}
REVEALS = {                      # (place, what it shows, the tight place before it) (DESIGN 7.5)
    "1": ("M1", ("harbour", "wreck", "lighthouse"), "H1"),
    "2": ("L3", ("open sea north",), "L2"),
    "3": ("C5", ("harbour", "market", "bell tower"), "C2"),
    "4": ("S1", ("harbour", "market", "bell tower", "open sea north"), "C5"),
}
FIRST_FRAME = ("H1", ("lighthouse", "wreck", "heap"))    # DESIGN 10.6, in both moments: seen over the rock and inside one frame
FRAME_MARGIN = 6.0               # degrees kept free at the edge of the frame
# A dead end of 7.7 is a room or a court off the way (the crypt in the church, the child's room in the house), not a place of the plan with
# one neighbour; what it gives must be in the data: a reveal at it (a view) or a clue at it (a clue, a story).
DEAD_ENDS = {"L3": "view", "H4": "clue", "C2": "clue", "L2": "clue"}
HERO = ("H2", "H3", "M3", "M4", "L2", "C3", "S1")       # DESIGN 7.6

# ------------------------------------------------------------------------------------------------------------------------------- what the author is asked
# Where the design says two things, the reading taken by this data (the author confirms or corrects).
READINGS = {
    "heap": "7.3 lists H1 to H2 as 'both'; 7.4, 8.1 (T1) and 10.6 say the heap closes the quay in B. Read: H1 to H2 is open in A only.",
    "berth": "7.3 has no way into K1; 8.2 says the gate rusts open and the Alba lies in the inner harbour. Read: H2 to K1 through the gate, B after Q1.",
}
# Rules of 7.9 that the design as written does not meet: reported as findings, not failures, until the author rules on each.
UNDER_REVIEW = {
    "loop church": "the church has no loop: C3 and C4 hang off the ramp from L3, and the road passes C1, C2, C5 once",
    "loop summit": "the summit is the end of the road and has no loop",
    "cross summit": "the summit has no place where the moments must be crossed",
    "dead end C2": "7.7 names a clue in the crypt; 8 has no clue there (the Alba's log is on her deck, K1)",
    "reveal 3 market": "from the west balcony the summit hides the market",
}
