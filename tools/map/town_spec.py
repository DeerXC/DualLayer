"""town_spec.py - the compact town of docs/DESIGN.md 7 and 8 as data: tiers, places, ways, obstacles, puzzles, loops, reveals and dead ends.

Only numbers and names live here; the checks and the pictures are in town_paper.py (`python tools/dlmap.py spec`). Every number of the
map is set in this file and nowhere else. A place is (x, z, y) in metres: x east, z north (uphill), y up, as the game (left-handed, Y up;
yaw 0 looks north). The sea is south of the town and the gorge east of it; the town climbs from the sea to the north, so it faces the
low sun of A, which stands in the south-west (tools/map/dlt.py A_SUN_FROM), and the first frame looks north at the tower with the sun behind.
The sizes are targets, to be judged in clay (DESIGN 14).
"""

# ------------------------------------------------------------------------------------------------------------------------------- the ground
# The wall closes the town on three sides; the harbour lies south of it, the gorge east of it (DESIGN 7.2).
SEA_Y = 0.0                                   # the water; heights of this file are over it (the old town had it at -7.3: the export shifts)
QUAY_OVER_SEA = 1.0                           # the paving of the quay over the water, at least
WALL_BOX = (-46.0, 16.0, 37.0, 98.0)          # x0, z0, x1, z1 of the town inside the wall (the harbour wall is its south side)
HARBOUR_BOX = (-44.0, 2.0, 12.0, 14.0)        # the quay, outside the wall and open to the sea
GORGE_BOX = (38.0, 2.0, 52.0, 98.0)           # the gorge, outside the east wall, closed by its own cliffs (DESIGN 7.2)
WALL_OVER_INSIDE = 5.0                        # metres the wall stands over the lane inside it, at least
WALL_OVER_OUTSIDE = 15.0                      # metres over the ground outside it, at least
TOWER_TOP = 55.0                              # the top of the bell tower in A

# key: (name, height of its street, x0, z0, x1, z1)
TIERS = {
    0: ("harbour", 1.0, -44.0, 2.0, 12.0, 14.0),
    1: ("market street", 3.0, -44.0, 18.0, 34.0, 38.0),       # the street climbs from 3 m at the sea gate to 10 m at the east fork
    2: ("garden terrace", 16.0, -34.0, 44.0, 34.0, 64.0),
    3: ("citadel", 30.0, -26.0, 70.0, 34.0, 94.0),
}

# ------------------------------------------------------------------------------------------------------------------------------- places
# key: (name, tier, "wall" (on the east wall) or "gorge", x, z, y). A place is where a way begins or ends, where a puzzle is acted, or where the eye stands.
PLACES = {
    "quay":         ("the quay (start)", 0, -24.0, 6.0, 1.0),
    "sea_stair":    ("the sea stair, flooded in B", 0, -16.0, 6.0, 1.0),
    "gate_foot":    ("the foot of the sea gate ramp", 0, -14.0, 10.0, 1.0),
    "sea_gate":     ("the sea gate", 1, -14.0, 18.0, 3.4),
    "bakery":       ("the bakery", 1, -25.0, 24.0, 3.6),
    "cellar":       ("the bakery cellar", 1, -25.0, 26.0, 0.8),
    "alley_w":      ("the west stair alley", 1, 0.0, 25.0, 5.6),
    "alley_e":      ("the east stair alley", 1, 16.0, 29.0, 7.8),
    "east_fork":    ("the east fork", 1, 30.0, 34.0, 10.0),
    "wall_gate":    ("the gate of the wall walk", 1, 33.0, 35.0, 10.0),
    "wall_mid":     ("the wall walk at the lookout", "wall", 37.0, 42.0, 19.0),
    "lookout":      ("the wall lookout tower", "wall", 37.0, 38.0, 22.0),
    "wall_break":   ("the break in the wall walk", "wall", 37.0, 48.5, 19.0),
    "wall_end":     ("the end of the wall walk", "wall", 37.0, 56.0, 19.0),
    "east_lane":    ("the east lane", 2, 24.0, 46.0, 16.0),
    "terrace_w":    ("the west end of the garden terrace", 2, -26.0, 54.0, 16.0),
    "alley_mouth":  ("the mouth of the narrow alley (R2)", 2, 3.0, 48.0, 16.0),
    "terrace":      ("the garden terrace", 2, 10.0, 54.0, 16.0),
    "well":         ("the well and the cistern square", 2, 14.0, 54.0, 16.0),
    "cistern":      ("the cistern", 2, 18.0, 52.0, 10.5),
    "depths":       ("the depths of the cistern", 2, 24.0, 50.0, 10.5),
    "drain":        ("the drain of the cistern", "gorge", 40.0, 54.0, 3.0),
    "gorge_floor":  ("the gorge floor (R3)", "gorge", 45.0, 50.0, 2.0),
    "ladder_foot":  ("the rock shelf at the foot of the ladder", "gorge", 43.0, 62.0, 4.0),
    "ladder_mid":   ("the half-way rest of the ladder", "gorge", 43.0, 72.0, 18.0),
    "ledge":        ("the ledge of the apprentice", "gorge", 47.0, 74.0, 18.0),
    "ladder_top":   ("the top of the cliff path", 3, 33.0, 80.0, 30.0),
    "citadel":      ("the citadel square", 3, 10.0, 80.0, 30.0),
    "slide_top":    ("the top of the landslide", 3, -20.0, 72.0, 30.0),
    "slide_foot":   ("the foot of the landslide", 2, -26.0, 60.0, 16.0),
    "tower_door":   ("the tower door and the breach", 3, 4.0, 82.0, 30.0),
    "stair_end":    ("where the stair of B ends in air", 3, 4.0, 86.0, 41.0),
    "beacon":       ("the beacon platform (R4)", 3, 4.0, 86.0, 52.0),
    "aqueduct":     ("the aqueduct catwalk", "gorge", 50.0, 58.0, 19.0),
}
START = "quay"
GOAL = "beacon"

# Where a switch is refused (DESIGN 3.1): the moment a place may not be switched into. The ladder foot is a shelf over the stream so that
# it is not listed.
# place -> (moment, puzzle that lifts it or None)
REFUSED = {
    "sea_stair": ("B", None),         # under water in B
    "cellar": ("B", 3),               # drowned in B unless the hatch was shut in A
    "cistern": ("A", None),           # full of water in A
    "depths": ("A", None),
    "drain": ("A", None),
    "ladder_mid": ("B", None),        # no ladder in B
    "aqueduct": ("B", None),          # no catwalk in B
    "beacon": ("B", None),            # the top of the tower fell
}

# ------------------------------------------------------------------------------------------------------------------------------- ways
# (from, to, moments, one way, kind, puzzle that opens it or None). Only an act opens a way (leave, water, tell); a splice opens nothing, it
# is a way of A and a way of B walked one after the other. moments: "AB" both, "A" only in the evening, "B" only in the present.
# A way of one moment is walked only in that moment; a one-way way only from `from` to `to`.
WAYS = [
    ("quay", "sea_stair", "AB", False, "quay", None),
    ("sea_stair", "gate_foot", "A", False, "quay", None),                # flooded in B: the first switch
    ("gate_foot", "sea_gate", "B", False, "ramp", 1),                     # B: the gate stands open; the crate of A is the step up the fallen ramp
    ("sea_gate", "bakery", "AB", False, "street", None),
    ("bakery", "terrace_w", "AB", False, "stair", None),                  # the bakery stair
    ("sea_gate", "alley_w", "AB", False, "street", None),
    ("alley_w", "alley_e", "AB", False, "street", None),
    ("alley_e", "east_fork", "AB", False, "street", None),
    ("bakery", "cellar", "A", False, "stair", None),                      # the cellar is walked in A; in B only after puzzle 3
    ("bakery", "cellar", "B", False, "stair", 3),
    ("alley_w", "alley_mouth", "AB", False, "stair", None),
    ("alley_mouth", "terrace", "AB", False, "street", None),
    ("alley_e", "terrace", "AB", False, "stair", None),
    ("east_fork", "east_lane", "AB", False, "lane", None),
    ("east_lane", "terrace", "AB", False, "street", None),
    ("east_fork", "wall_gate", "AB", False, "street", None),
    ("wall_gate", "wall_mid", "B", False, "wall", None),                  # a guard in A
    ("wall_mid", "lookout", "AB", False, "stair", None),
    ("wall_mid", "wall_break", "AB", False, "wall", None),
    ("wall_break", "wall_end", "A", False, "wall", None),                    # broken in B
    ("wall_end", "terrace", "AB", True, "drop", None),
    ("terrace_w", "terrace", "AB", False, "street", None),
    ("terrace", "well", "AB", False, "street", None),
    ("well", "cistern", "B", False, "shaft", 4),                          # silted in B unless the sluice was shut in A
    ("cistern", "drain", "B", False, "tunnel", None),
    ("cistern", "depths", "B", False, "vault", None),
    ("drain", "gorge_floor", "B", False, "tunnel", None),
    ("gorge_floor", "ladder_foot", "AB", False, "path", None),
    ("ladder_foot", "ladder_mid", "A", False, "ladder", None),            # rotted in B
    ("ladder_mid", "ledge", "AB", False, "path", None),
    ("ladder_mid", "ladder_top", "A", False, "ladder", None),
    ("ladder_top", "citadel", "AB", False, "street", None),
    ("citadel", "slide_top", "AB", False, "street", None),
    ("slide_top", "slide_foot", "B", True, "landslide", None),            # in A houses stand where the slope came down
    ("slide_foot", "terrace_w", "AB", False, "street", None),
    ("citadel", "tower_door", "AB", False, "street", None),
    ("tower_door", "stair_end", "B", False, "stair", None),                  # the door is locked in A; the breach of B
    ("stair_end", "beacon", "A", False, "stair", None),                      # the stair of B ends in air
    ("terrace", "aqueduct", "A", False, "catwalk", None),                 # built last (DESIGN 12)
]

# ------------------------------------------------------------------------------------------------------------------------------- obstacles
# (place or "from-to" of a way, moment it stands in, cause). DESIGN principle 6: in A a cause is "people", in B "time".
OBSTACLES = [
    ("sea_stair-gate_foot", "B", "time", "the storm took the quay wall: the stretch is under water"),
    ("gate_foot-sea_gate", "A", "people", "the portcullis is down for the night"),
    ("gate_foot-sea_gate", "B", "time", "the ramp fell: a wall of 2.4 m under the open gate"),
    ("wall_gate-wall_mid", "A", "people", "a guard at the gate of the wall walk"),
    ("wall_break-wall_end", "B", "time", "the wall walk collapsed mid-span"),
    ("well-cistern", "B", "time", "silted to the roof, unless the sluice was shut in A"),
    ("well-cistern", "A", "people", "the well house is locked by the water keeper; the cistern is full"),
    ("cistern-drain", "A", "people", "the drain is shut by its grate: the cistern holds the town's water"),
    ("drain-gorge_floor", "A", "people", "the drain is shut by its grate"),
    ("cistern-depths", "A", "people", "the vault is full of the town's water"),
    ("ladder_mid-ladder_top", "B", "time", "the ladder rotted"),
    ("ladder_foot-ladder_mid", "B", "time", "the ladder rotted"),
    ("slide_top-slide_foot", "A", "people", "houses stand where the slope came down in B"),
    ("tower_door-stair_end", "A", "people", "the tower door is locked by its keeper"),
    ("stair_end-beacon", "B", "time", "the stair fell with the upper floors"),
    ("bakery-cellar", "B", "time", "the cellar is drowned, unless its hatch was shut in A"),
    ("terrace-aqueduct", "B", "time", "the aqueduct fell: only its piers stand"),
]

# The heights of the obstacles that the body must not climb (metres), and the gap of the wall walk.
RAMP_WALL = 2.4               # the fallen ramp under the sea gate in B
CRATE_HEAP = 1.2              # the stone of the crate of A, in B
WALL_BREAK_GAP = 5.0          # the break of the wall walk in B, across

# ------------------------------------------------------------------------------------------------------------------------------- puzzles
# no: (place where it is acted, act, the place where its result is seen, the moment it is acted in)
PUZZLES = {
    1: ("gate_foot", "leave", "gate_foot", "A"),
    2: ("wall_break", "splice", "wall_break", "A"),
    3: ("bakery", "tell", "cellar", "A"),
    4: ("well", "water", "cistern", "A"),
    5: ("tower_door", "splice", "stair_end", "B"),
    6: ("beacon", "light", "beacon", "A"),
}
ACTS = ("splice", "leave", "water", "tell", "light")
OPTIONAL = (2, 3)                     # the lower town is free: these are taken in any order or not at all
HARD_GATES = (1, 5)                   # the sea gate and the tower

# Puzzle 1 is acted at the gate foot, but its crate is pushed from the quay: the act of a puzzle may be at most this far from its result.
NEAR = 30.0

# ------------------------------------------------------------------------------------------------------------------------------- loops
# name: (places in order, what the moments change on it)
LOOPS = {
    "lower": (["sea_gate", "bakery", "terrace_w", "terrace", "alley_mouth", "alley_w", "sea_gate"], "the cellar of the bakery (puzzle 3) on it"),
    "east": (["east_fork", "wall_gate", "wall_mid", "wall_break", "wall_end", "terrace", "east_lane", "east_fork"], "the wall: guarded in A, broken in B"),
    "gorge": (["well", "cistern", "drain", "gorge_floor", "ladder_foot", "ladder_mid", "ladder_top", "citadel", "slide_top", "slide_foot", "terrace_w", "terrace", "well"],
              "B down, A up, B down again"),
}

# ------------------------------------------------------------------------------------------------------------------------------- landmarks and reveals
# key: (name, x, z, top). Each is seen before it is reached (DESIGN 7.7).
LANDMARKS = {
    "tower": ("the bell tower", 4.0, 86.0, TOWER_TOP),
    "aqueduct": ("the aqueduct", 46.0, 58.0, 30.0),
    "sea_gate": ("the sea gate", -14.0, 16.0, 12.0),
    "gorge": ("the gorge", 45.0, 40.0, 2.0),
    "sea": ("the sea", -10.0, -10.0, 0.0),
    "harbour": ("the harbour", -16.0, 6.0, 1.0),
    "town": ("the town", -4.0, 50.0, 20.0),
}
# key: (place of the eye, landmarks seen, the tight place before it)
REVEALS = {
    "R1": ("quay", ("tower", "aqueduct"), None),
    "R2": ("alley_mouth", ("gorge", "sea", "aqueduct"), "alley_w"),
    "R3": ("gorge_floor", ("aqueduct", "tower"), "drain"),
    "R4": ("beacon", ("town", "sea", "harbour"), "stair_end"),
}
EYE = 1.6                     # metres of the eye over the place

# ------------------------------------------------------------------------------------------------------------------------------- dead ends
DEAD_ENDS = {
    "cellar": "puzzle 3 and its family's story, told by objects",
    "lookout": "the first view of the gorge and the aqueduct",
    "ledge": "the apprentice of the tower keeper (A): where the tower stair broke",
    "depths": "the shut sluice seen from inside: why the vault is dry",
    "aqueduct": "the view down the gorge to the sea (A)",
}
