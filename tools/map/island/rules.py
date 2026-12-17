"""The rules of the day (docs/DESIGN.md 3.14): what the storm makes of a thing, by the facts of the place it is left in.

A row is (thing, needed facts, forbidden facts, result): the thing, at a place that has every needed fact and none
of the forbidden, gives the result in the night. The first row of a thing that matches decides; a thing that no row
matches is as it was (src/scene/Ledger.h Apply). The state of noon carries into the evening, and the evening's into
the night; the table is the step into the night (DESIGN 3.3), and the moments are folded by the caller.

Every name is a string here; `cooked` turns them into the indices of the town file (tools/map/dlt.py, the rules
section), so a name that is not in its list stops the build.
"""

THINGS = (
    'a light thing',      # 3.14 wind: canvas, bunting, empty crates; 12.1
    'the bunting line',   # 8.8; 12.1
    'the awning',         # 8.6: the fish shop's awning on its wooden pole
    'the aerial',         # 3.14 radio; 8.8
    'the timber prop',    # 3.14 load; 8.10; 12.1
    'the block',          # 3.14 load (propped by stone); 8.10: the block on Gou's handcart; 12.1
    'a crate of apples',  # 8.10: the first try that fails
    'a candle',           # 3.14 rain (fire in the open); 8.6; 12.1
    'a lamp under glass', # 3.14 rain; 8.6; 12.1
    'paper',              # 3.14 rain; 12.1
    'a person',           # 3.14 tide; 8.9; 12.1
    'the barrel',         # 8.6: the barrel outside the net loft
)

FACTS = (                 # at most 8 (src/scene/Ledger.h kMaxFacts)
    'open sky',           # 3.6; 12.1
    'under the eaves',    # 3.6; 12.1
    'below the tide line',  # 3.6; 12.1
    'bearing a load',     # 3.6
    "the aerial's line",  # 12.1: something hangs on the aerial (3.14 radio)
    'tied down',          # 3.14 wind: "not tied down"; 3.6 tie
)

RESULTS = (
    'blown away',         # 3.14 wind; 12.1
    'smashes something',  # 3.14 wind; 8.6: the awning smashes the window
    'flooded',            # 3.14 tide; 12.1
    'washed away',        # 3.14 tide; 8.6: the barrel is gone
    'broken',             # 3.14 load; 12.1
    'standing',           # 3.14 load; 12.1
    'out',                # 3.14 rain; 12.1
    'lit',                # 3.14 rain; 12.1
    'soaked',             # 3.14 rain
    'whole',              # 3.14 rain
    'received',           # 3.14 radio; 12.1
    'noise',              # 3.14 radio; 12.1
)

RULES = (
    # Wind (3.14; 8.6 the awning; 8.8 the bunting): a light thing not tied down
    ('a light thing', (), ('tied down',), 'blown away'),
    ('the bunting line', (), ('tied down',), 'blown away'),
    ('the awning', (), ('tied down',), 'smashes something'),
    # Radio (3.14; 8.8): the aerial with something hanging on it, or straight
    ('the aerial', ("the aerial's line",), (), 'noise'),
    ('the aerial', (), (), 'received'),
    # Load (3.14; 8.10): propped by timber or by stone, with the weight on it
    ('the timber prop', ('bearing a load',), (), 'broken'),
    ('a crate of apples', ('bearing a load',), (), 'broken'),
    ('the block', ('bearing a load',), (), 'standing'),
    # Rain (3.14; 8.6 the candles): fire and paper in the open, or under glass and under the eaves
    ('a candle', ('open sky',), (), 'out'),
    ('a candle', ('under the eaves',), (), 'lit'),
    ('a lamp under glass', (), (), 'lit'),
    ('paper', ('open sky',), (), 'soaked'),
    ('paper', ('under the eaves',), (), 'whole'),
    # Tide (3.14; 8.6 the barrel; 8.9 the people on the quay): below the surge line
    ('a person', ('below the tide line',), (), 'flooded'),
    ('the barrel', ('below the tide line',), (), 'washed away'),
)
# Not in the table (DESIGN states them elsewhere or leaves them open):
# - People (3.14 last row): what people learned or were given changes what they do; that is talk and flags (3.11, 3.5).
# - 8.8, the second try: bunting left untied is tied again to the aerial by festival people, an act of people that
#   this table of the storm does not hold.
# - 8.8, the third try: the aerial is already bent in the evening by the bunting of noon; a step from noon to the
#   evening, which this table of the night does not hold.
# - Paper is a light thing too (3.14 wind); which of wind and rain decides for loose paper is not stated.
# - Where a thing blown away is caught, and what it smashes (3.14 wind), are not data of a row.
# - The handcart (12.1 things) and the stage (8.9) have no rule of their own.


def cooked():
    """The table as the town file holds it: (things, facts, results, rows of (thing, need, forbid, result) as indices
    and bits of facts). A name that is not in its list raises ValueError."""
    def bits(names):
        out = 0
        for name in names:
            out |= 1 << FACTS.index(name)
        return out
    rows = [(THINGS.index(thing), bits(need), bits(forbid), RESULTS.index(result))
            for thing, need, forbid, result in RULES]
    return list(THINGS), list(FACTS), list(RESULTS), rows
