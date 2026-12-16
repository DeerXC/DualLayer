"""What there is to find in the harbour and the market (docs/DESIGN.md 7.7, 9): the content of the harbour slice, as one table.

One row is one thing in one place, in the moments it is in. Its kind says how the game shows it:
    story     a scene made of props, with no text (9: nothing is told by text but the lines of the people, the marks they made and the notebook)
    person    a figure that stands in A (and the boatman of the first minute, in B: his line is heard at the start, scene/Town.h kFirstVoice)
    view      an overlook: standing there reveals the map round it (scene/MapMemory.h)
    clue      a mark that is read (E), its line goes to the notebook page of its question (8)
    reward    a clue that is a reward of exploring (7.7): only on a way that is not the obvious one
    mark      a mark of the child (8.5) or of a person, read, and a line of the notebook of Q4
    landmark  a thing the picture of a question needs, which the game already has (the gate, the crane)
    way       a way that only one moment has (it is geometry; this row names it for the plan)
    act       a thing that is done in A (the game already has them: Q1, T2)
`prop` names the builder of island/parts/scenes.py; `look` what a mark is drawn as (island/parts/looks.py: on a wall or on its floor); `read` is the line of a mark, in English: it is the key of its Japanese in data/text_ja.tsv (tests/test_text.cpp).
Positions are in the plan of the island (x east, y north, z up): `q(x, d)` is the point of the quay `d` metres behind its edge over the water.
A row gives no height: a find stands on what holds it (`settle`, DESIGN 7.10). With no `on` that is the floor of the plan under its place: the floor of the house it is in, else
the way it is on, else the drawn ground. `on` names any other floor: 'roof:<tag>' the roof of a house, 'way:<id>' one way where two cross, or a floor of spec.FLOORS (the mole, the
upper hall, the crypt, the belfry); `over` lifts it from that floor (a box on a table). So when the ground or a way is drawn again, the finds go with it.
"""
import math
from dataclasses import dataclass, field

from .lots import quay_frame
from . import spec
from .terrain import quay_face


def olive_xy(key):
    """(x, y) of a point of the olive favour: (u, v) of spec.OLIVE in the frame of the roof house by the sea stair."""
    t, n, o = quay_frame(spec.OLIVE['x'])
    p = o + t * spec.OLIVE[key][0] + n * spec.OLIVE[key][1]
    return float(p[0]), float(p[1])


def hut_xy(key):
    """(x, y) of a point (u, v) of spec.HUT_BOX in the frame of the lock keeper's hut (u east from its middle, v north from its south wall)."""
    u, v = spec.HUT_BOX[key]
    return spec.HUT['c'][0] + u, spec.HUT['c'][1] - spec.HUT['d'] / 2 + v


def q(x, d):
    """(x, y) on the quay, d metres behind its front edge (the quay is 6.7 m wide)."""
    return x, quay_face(x) + d


@dataclass
class Find:
    id: str
    kind: str
    xy: tuple
    moments: str = 'AB'
    desc: str = ''                  # the author's description, for the plan and the notebook of the design
    question: str = ''
    prop: str = ''
    args: dict = field(default_factory=dict)
    read: str = ''
    after: str = ''
    district: str = 'harbour'
    on: str = ''                    # what holds it, when it is not the floor of the plan under its place (the module's notes)
    over: float = 0.0               # its height over that floor
    at: float = None                # a height that a part computes (a window of the lighthouse's stair), never a number of the table
    z: float = None                 # the height of its floor, made by `settle`


def F(id_, kind, x, y, moments='AB', desc='', question='', prop='', read='', after='', district='harbour', on='', over=0.0, at=None, **args):
    return Find(id_, kind, (float(x), float(y)), moments, desc, question, prop, args, read, after, district, on, float(over), at)


def harbour():
    ox, oy = olive_xy('woman')
    f = []
    a = f.append
    # ---- the pier and the mole: the end of the pier is the first lesson of the lantern (T3), the mole the first place that is seen and not reached
    a(F('boatman', 'person', 8.0, -32.9, 'B', 'the boatman who brought the traveller, in his skiff along the pier, turned to the start (10.6)', 'Q4', prop='skiff', off=(-1.1, 0.0), coat='boatman', facing=1.24,
        read="THE BOATMAN: SEE THE LIGHTHOUSE UP THERE? DARK EVER SINCE THAT NIGHT, TWELVE YEARS NOW. NOBODY HERE WILL SAY WHY."))
    a(F('carving', 'clue', spec.PIER_X, quay_face(spec.PIER_X) - spec.PIER_LEN + 0.6, 'A', 'carved on the last bollard (in B, read inside the circle of the lantern)', 'Q1'))
    a(F('fair boats', 'story', 9.9, -35.6, 'A', "the fair's boats moored along the pier, a net half mended on its deck", prop='net_mender'))
    a(F('fisherman', 'person', 8.5, -36.6, 'A', 'the fisherman mending his net', prop='person', coat='fisher', facing=0.0, read='THE FISHERMAN: A TORN NET AND A GOOD TIDE. MEND NOW, FISH TOMORROW.'))
    a(F('mole lanterns', 'story', -9.0, -44.3, 'A', "the fair's paper lanterns along the mole", on='mole', prop='paper_lanterns', length=18.0))
    a(F('mole gulls', 'story', -9.0, -46.0, 'B', 'gulls nesting in the parapet of the mole', on='mole', over=spec.MOLE_WALL['height'], prop='nest'))
    a(F('mole view', 'view', 20.0, -44.7, 'AB', 'the whole town from the mole: harbour, market, lanes, the bell tower and the lighthouse', on='mole'))
    a(F('name board', 'clue', -22.6, -41.4, 'B', "the Alba's name board, thrown onto the mole by the sea", 'Q1', on='mole', look='name board', read="A BOARD, SALT-WHITE: ALBA. THE PAINT OF HER NAME OUTLASTED HER."))
    a(F('mole boy', 'person', 46.0, -36.7, 'A', 'a boy fishing off the mole, his line in the water', on='mole', prop='person', coat='boy', facing=3.0, read='THE BOY: THE BIG ONES ONLY BITE WHEN IT IS ABOUT TO RAIN.'))
    a(F('mole line', 'story', 46.0, -36.7, 'B', 'his line, still tied to the ring, in the weed', on='mole', prop='ring_line'))
    a(F('mole lamp', 'story', 33.0, -42.1, 'AB', 'the harbour lamp half way along the mole: lit in A, its glass broken in B', on='mole', prop='mole_lamp'))
    # ---- the quay: the fair in A, its marks in B
    a(F('quay stall w', 'story', *q(-17.0, 5.3), 'A', "a stall of the fair being packed, a child asleep on the crates", prop='stall', awning='red'))
    a(F('quay stall m', 'story', *q(31.0, 5.3), 'A', 'a stall: fried fish, a lantern, a cat', prop='stall', awning='blue'))
    a(F('quay stall e', 'story', *q(20.5, 5.3), 'A', 'a stall of nets and floats', prop='stall', awning='gold'))
    a(F('fair crowd', 'person', *q(-14.0, 1.2), 'A', 'two women at the rail, watching the shut gate', prop='person', coat='woman', facing=3.14, read='TWO WOMEN: THE GATE IS SHUT AND THE BOATS ARE WAITING. THE ORDER CAME FROM ABOVE, THEY SAY.'))
    a(F('quay barrels', 'story', *q(36.2, 5.8), 'AB', 'barrels of the fair (A); the same barrels, burst and white with salt (B)', prop='barrels'))
    a(F('quay pots', 'story', *q(-19.0, 5.6), 'B', 'a quay garden: pots of herbs and a cat, kept by the people who stayed', prop='planters', wild=True))
    a(F('what lasts', 'story', 9.2, -31.0, 'B', 'black piles stand, pale posts are stubs: what lasts (10.7)', prop='pile_marks'))
    # ---- the west quay: the lock keeper, the gate, the hut
    a(F('waiting boats', 'story', *q(-16.0, 1.6), 'AB', "A: the fair's boats waiting inside the shut gate; B: their rings, empty", prop='rings'))
    a(F('hut supper', 'story', -27.0, -23.0, 'A', "the lock keeper's supper on the table, Mira's chair pulled out", prop='table_supper', plates=2))
    a(F('hut shelf', 'story', *hut_xy('drowned'), 'B', "his low shelf of drowned things on the tide line: a boot, a bottle, a child's shoe", prop='shelf'))
    a(F('hut table', 'story', -27.0, -23.0, 'B', "his table, the cloth stained by the sea that stood over it", prop='table_supper', plates=0))
    a(F('papers box', 'act', *hut_xy('table'), 'A', "his box of papers on his table, under the tide line; carried to the high shelf above it, his diary is in it in B (P3, parts/prepare.py)", over=spec.HUT_BOX['table_h']))
    a(F("alba's log", 'reward', -15.0, -30.95, 'B', "the Alba's log on her deck, once the gate is open (the thing `alba's log`, parts/q1.py)", 'Q4', on='alba_deck', after='gate'))
    a(F('seed woman', 'person', ox, oy, 'A', 'the woman with an olive seed and a pot of earth, and no sun where she lives (P2)', prop='person', coat='woman', facing=3.0,
        read='THE WOMAN: A SEED FROM MY MOTHER\'S TREE, AND NO SUN WHERE I LIVE.'))
    sx, sy = olive_xy('sun')
    a(F('olive pot', 'act', *olive_xy('shade'), 'A', 'her pot of earth on the step in the shade; carried to the sunny step by her door, it is an old olive in B (P2, parts/prepare.py)', on='olive_step'))
    a(F('olive words', 'mark', sx, sy, 'B', 'her line, read in the crown of the olive she planted (a mark the size of a coin)', 'Q1', on='olive_crown', after='olive', coin=True, big='olive pot',
        read='THE OLD WOMAN, UNDER HER TREE: I PRESSED THE SEED IN THAT NIGHT. ALL NIGHT THE ALBA SOUNDED HER HORN OUTSIDE THE SHUT GATE.'))
    a(F('olive crown view', 'view', sx, sy, 'B', 'the harbour from the crown of her olive', on='olive_crown', after='olive'))
    # ---- the harbour office
    a(F('office stove', 'story', 4.2, -13.0, 'AB', 'the stove of the ground floor (a solid of solids/office.py, drawn by art/harbour/office.py): a kettle on it (A), rusted, the kettle gone (B)'))
    a(F('order book', 'clue', 0.2, -13.0, 'B', "the harbourmaster's order book, open at that night", 'Q1', on='office_upper', look='book stand', read="ORDER BOOK: AFTER SUNSET THE SEA GATE IS SHUT. NO EXCEPTIONS. BY ORDER.", after='crate'))
    # ---- the corner house: a roof terrace in A, a ruin that is walked in B
    a(F('corner garden', 'story', -4.95, -13.9, 'A', 'a roof garden: basil in pots, a washing line, an old man and his chair', on='roof:corner', prop='planters', wild=False))
    a(F('corner washing', 'story', -4.95, -12.0, 'A', 'washing hung to dry in the evening wind', on='roof:corner', prop='washing_line', length=2.6))
    a(F('corner man', 'person', -4.3, -14.3, 'A', 'an old man on the roof, a pipe, looking at the sea', on='roof:corner', prop='person', coat='elder', facing=-1.6, read='THE OLD MAN: A BAD SKY TONIGHT. MY KNEES KNOW IT BEFORE THE GLASS DOES.'))
    a(F('corner supper', 'story', -4.95, -13.0, 'B', 'a table set for supper, under the tide line on the wall: the family never sat down', on='corner_upper', prop='table_supper', plates=3))
    a(F('corner lamp', 'story', -5.4, -12.7, 'B', 'a lamp lit by someone who stayed', on='corner_upper', prop='lamp_stand'))
    a(F('corner ruin', 'way', -4.95, -19.5, 'B', 'the corner house fell in: its rubble climbs to the first floor, its back wall to the lane', over=spec.CORNER['ledge']))
    # ---- the sheds and the roof by the sea stair: the roofs are the second street
    a(F('crates', 'way', 29.0, -21.3, 'A', "the fair's crates, stacked to the roof of the second shed: the ladder of A", on='crate'))
    a(F('crate marks', 'story', 30.4, -21.4, 'B', 'pale stubs and rope ends where the crates stood: raw timber is gone in B (10.7)', prop='stubs'))
    a(F('planks', 'act', 30.9, -24.2, 'A', 'two planks on the quay, one pale, one tarred black, and a slot across the roofs of the first two sheds (P1, parts/prepare.py)'))
    a(F('plank bridge', 'way', 30.0, -18.6, 'B', 'the roof of the second shed fell in; the tarred plank laid in A still spans the gap to the loft', on='roof:shed2', after='plank'))
    a(F('mira letter', 'clue', 25.9, -14.8, 'B', "a letter under the nets, never opened: the loft was cut off when the second shed fell", 'Q1', on='roof:shed1', after='plank',
        look='letter', read='A LETTER UNDER THE NETS, NEVER OPENED. FATHER, I SIGNED ON THE ALBA FOR ONE NIGHT. DONT BE ANGRY. BACK BY MORNING. MIRA.'))
    a(F('loft nets', 'story', 25.1, -15.0, 'B', 'the nets fallen from their rusted hooks in the loft, shut off since the second shed fell (art/harbour/loft.py)', on='roof:shed1', after='plank'))
    a(F('shed roofs view', 'view', 32.7, -19.0, 'AB', 'the whole harbour from the roofs of the sheds (overlook 2)', on='roof:shed2'))
    a(F('shed rope', 'story', 34.5, -17.0, 'AB', 'a coil of tarred rope (it lasts) beside a pale stub (rotted)', on='ground', prop='rope_coil'))
    a(F('east shed', 'way', 36.2, -20.5, 'B', 'the east shed fell in: its rubble is a ramp from the quay to the roofs', over=2.0))
    a(F('east shed nest', 'story', 36.8, -15.6, 'B', 'a bench and a brazier made of boat timber by the people who stayed', on='roof:shed3', prop='brazier', against_wall=True))
    a(F('sea roof view', 'view', 20.3, -11.4, 'AB', 'the sea stair from above, the market terrace and the clock of the hall', on='roof:sea_roof'))
    a(F('sea roof garden', 'story', 20.3, -13.2, 'AB', 'a bench, a telescope on a post, planters (A); the same, wild (B)', on='roof:sea_roof', prop='planters', wild=None))
    a(F('sea roof bench', 'story', 21.6, -12.0, 'AB', 'a bench facing the stair', on='roof:sea_roof', prop='bench', against_wall=True))
    # ---- the slipway, the crane, the east
    a(F('slip', 'story', 41.7, -30.6, 'AB', "the old cradle: the fair's crates (A), the rails running into the water (B)", prop='cradle'))
    a(F('crane', 'landmark', 38.4, -27.4, 'AB', 'the crane of the slipway'))
    a(F('east stair cat', 'story', 42.0, -23.4, 'AB', 'the lamp at the foot of the east stair: a cat on the step (A); its saucer (B)', prop='cat_saucer'))
    a(F('rocks cairn', 'story', 49.9, -0.4, 'B', 'a cairn of beach stones with a ribbon on it, built by a child at low tide', prop='stone_pile'))
    a(F('tide pools', 'story', 53.2, -22.6, 'B', 'tide pools, driftwood and the ribs of a boat on the rocks of the east cove', prop='boat_ribs'))
    a(F('east view', 'view', 52.2, -7.0, 'B', "the east side of the island and the mainland's lighthouse across the water"))
    # ---- the warehouse lane
    a(F('lane nets', 'story', -11.8, -11.08, 'A', "nets hung across the lane from wall to wall, drying: the way ducks under them", prop='nets_hung', span=3.0))
    a(F('lane hooks', 'story', -11.8, -11.08, 'B', 'the rusted hooks of the nets and the tide line on the wall', prop='hooks_row', up=0.4, band=0.2))
    a(F('chalk 1', 'mark', 4.6, -10.3, 'AB', "the child's first chalk mark on the lane wall: a house with a ladder and a star", 'Q4', look='chalk 1', read="CHALK ON THE WALL: A SMALL HOUSE, A LADDER, A STAR. THE CHILD'S HAND."))
    a(F('lane lamp', 'story', 23.2, -8.9, 'B', 'a lamp lit on a doorstep: the net mender lives here still', prop='lamp_stand'))
    a(F('warehouse doors', 'story', 40.0, -9.3, 'AB', 'barrels of the fair (A); the doors burst by the sea, salt on the stone (B)', prop='barrels'))
    a(F('mule trough', 'story', -13.0, -11.6, 'AB', 'a trough and a ring for the mules: the mule road begins', prop='trough', against_wall=True))
    return f


def market():
    f = []
    a = f.append
    d = 'market'
    a(F('stair head', 'view', 15.0, -9.4, 'AB', 'the harbour and the sea through the gap of the stair, the lighthouse above (overlook 1)', on='way:seastair', district=d))
    a(F('keeper searching', 'person', 11.0, -5.2, 'A', 'the lighthouse keeper looking for his child, a lantern in his hand', question='Q4', prop='person', coat='keeper', facing=2.4, read='THE KEEPER: HAVE YOU SEEN MY CHILD? I GAVE THE CHILD A LIGHT TO CARRY.', district=d))
    a(F('mason', 'person', 25.6, -8.0, 'A', 'the mason at the foot of the stall stair, looking up at the cracked lintel', question='Q2', prop='person', coat='mason', facing=-0.6, read='THE MASON: THE LINTEL IS CRACKED. AFTER THE FAIR I WILL MEND IT. UNTIL THEN TIMBER WILL HOLD.', district=d))
    a(F('stone pile', 'story', 24.0, -8.4, 'A', "the mason's pile of cut stone", question='Q2', prop='stone_pile', district=d))
    a(F('apple stack', 'story', 21.9, -8.9, 'A', "a crate of the fair's apples", on='square', question='Q2', prop='crates', district=d))
    a(F('buried stair', 'landmark', 26.2, -4.0, 'B', 'the stall stair filled to its vault: the picture of Q2', district=d))
    a(F('prop stub', 'clue', 28.28, -4.46, 'B', 'the rotted stub of the timber prop under the fallen lintel', 'Q2', look='stub', read='A STUB OF TIMBER, ROTTED THROUGH: THE PROP THAT HELD THE LINTEL. IT WAS ONLY EVER A STICK.', district=d))
    a(F('bunting hooks', 'story', 15.0, -3.8, 'B', 'the hooks of the fair\'s bunting in the front of the market hall, a rag of it still', prop='hooks_row', up=4.3, district=d))
    a(F('hall arch', 'clue', 15.0, -2.6, 'B', 'the arch of the market hall: its lintel on a stone pier, standing', 'Q2', look='plaque', read='THE HALL ARCH: ITS LINTEL ON A PIER OF STONE. IT HAS STOOD TWELVE YEARS.', district=d))
    a(F('ledgers', 'story', 13.9, 0.2, 'AB', 'the market ledgers on the counter, against the wall of the passage', prop='ledger_desk', ang=1.5708, against_wall=True, district=d))
    a(F('loggia view', 'view', 15.0, -2.2, 'AB', 'the loggia: the square, the harbour and the buried stair across it (the reveal of Q2)', on='hall_upper', district=d))
    a(F('hall table', 'story', 10.0, 0.6, 'A', "the fair committee's table and its accounts, a lantern, a half-eaten supper", on='hall_upper', prop='table_supper', plates=3, district=d))
    a(F('hall pigeons', 'story', 9.5, 0.6, 'B', 'pigeons in the rafters, a table gone to splinters', on='hall_upper', prop='nest', lift=spec.HALL_UPPER['wall'], along=math.pi / 2, district=d))   # on the first tie beam (landmarks.market_hall)
    a(F('hall clock', 'landmark', 15.0, 2.2, 'AB', 'the clock of the hall, stopped (B)', on='hall_upper', district=d))
    a(F('hall shrine', 'story', 14.0, 5.2, 'AB', 'a shrine in the wall of the hall lane: a candle (A), a candle still, newly lit (B)', prop='shrine', district=d))
    a(F('lemon tree', 'story', 29.5, 5.0, 'B', 'a lemon tree grown through the roof of a house, fruit on it', prop='lemon_tree', district=d))
    a(F('chalk 2', 'mark', 23.5, 5.0, 'AB', "the child's second mark: the same house, now with a boat", 'Q4', look='chalk 2', read='CHALK: THE SAME LITTLE HOUSE, AND NOW A BOAT BESIDE IT. THE CHILD WAS HERE.', district=d))
    a(F('orchard ladders', 'story', 39.6, -7.0, 'A', "olive pickers' ladders and baskets", on='orchard1', prop='ladders_baskets', district=d))
    a(F('orchard wild', 'story', 39.6, -7.0, 'B', 'wild grass, a ladder fallen, a basket green with moss', on='orchard1', prop='ladders_baskets', wild=True, district=d))
    a(F('mason wall', 'reward', 40.0, -2.4, 'B', "the mason's stone garden wall, standing, his mark cut in its cap", 'Q2', on='orchard2', look='cap stone', read="THE MASON'S WALL HOLDS. HIS MARK IS ON THE CAP: A SQUARE WITH A CROSS. HE BUILT WELL.", district=d))
    a(F('orchard view', 'view', 40.0, 0.8, 'AB', 'the top of the orchard: the east cove and the sea', on='orchard3', district=d))
    a(F('market shop sign', 'story', 0.2, -5.6, 'B', "a shop sign in the rubble of the fallen house of the market", prop='signpost', district=d))
    a(F('niche', 'story', -6.4, -6.6, 'AB', 'a niche with a candle half way up the west steps', prop='shrine', district=d))
    a(F('orchard gate', 'story', 35.9, -2.4, 'AB', 'a gate into the orchard: open (A), off its hinges (B)', prop='gate', district=d))
    return f


def church():
    f = []
    a = f.append
    d = 'church'
    a(F('steps note', 'clue', -34.0, -2.3, 'A', 'a note on the foot of the fair\'s timber steps: the rope of the bell is borrowed for the fair', 'Q3',
        look='note', read='A NOTE ON THE FIRST STEP: BELL ROPE BORROWED FOR THE FAIR. IT GOES BACK TOMORROW.', district=d))
    a(F('steps stubs', 'story', -35.3, -1.0, 'B', 'pale stubs where the fair\'s timber steps stood: raw timber is gone in B (10.7)', district=d))
    a(F('tarred rope', 'clue', -35.6, 4.7, 'B', 'a thick tarred rope hangs from the porch roof and lies across the square: it has lasted twelve years', 'Q3',
        look='rope', read='A THICK TARRED ROPE HANGS FROM THE PORCH ROOF AND LIES ACROSS THE SQUARE. TWELVE YEARS, AND IT HAS NOT ROTTED.', district=d))
    a(F('porch roof', 'view', -37.4, 3.4, 'A', 'the porch roof: the whole church square and the harbour below', on='porch_roof', district=d))
    a(F('ringer', 'person', -37.8, 10.0, 'A', 'the ringer, by the gold wheel, in the tower without its rope', 'Q3', prop='person', coat='mason', facing=-1.5,
        read='THE RINGER: I LENT THE ROPE TO THE FAIR. IT COMES BACK TOMORROW.', district=d))
    a(F('ringer chair', 'story', -38.2, 10.8, 'B', 'the ringer\'s chair, where he left it; a candle on the sill', prop='chair', district=d))
    a(F('tally', 'story', -38.8, 7.9, 'AB', 'the ringer\'s tally on the wall: a stroke for every bell he rang', prop='tally', district=d))
    a(F('gold wheel', 'landmark', -38.7, 9.6, 'AB', 'the gold wheel of the bell, low on the wall, with no rope (the thing `bell wheel`, parts/church.py)', district=d))
    a(F('belfry view', 'view', -37.0, 9.5, 'AB', 'the belfry: the whole island from the bell, in every direction (the best view of the game)', on='belfry', district=d))
    a(F('bell', 'landmark', -37.0, 9.5, 'AB', 'the bell, whole, hanging in its tower with no rope', on='belfry', over=0.7, district=d))
    a(F('pews', 'story', -47.0, 4.0, 'AB', 'the benches of the nave: in A a fair garland on each; in B pushed aside by the people who sheltered', prop='pews', district=d))
    a(F('altar', 'story', -52.2, 5.0, 'AB', 'the altar: a cloth and two candles; in B the cloth grey with damp', prop='altar', district=d))
    a(F('mule bells', 'story', -20.0, -11.5, 'AB', 'a trough and a ring on the mule road, a bell on a post for the mules', prop='trough', district=d))
    a(F('mule bend view', 'view', -31.8, -11.8, 'AB', 'the bend of the mule road: the harbour far below, the sea and the cliff of the headland ahead', district=d))
    a(F('mule shrine', 'story', -35.5, -6.4, 'AB', 'a shrine in the wall at the turn of the mule road: a candle, a ribbon, a coin', prop='shrine', district=d))
    a(F('road lemon', 'story', -19.7, 2.7, 'B', 'a lemon tree grown out of a wall of the church road, fruit on it', prop='lemon_tree', district=d))
    a(F('road bench', 'story', -23.7, 6.4, 'AB', 'a bench at the last bend before the square, facing the sea', prop='bench', district=d))
    a(F('grave candles', 'story', -54.7, 10.3, 'AB', 'candles on the ledge of the cemetery wall, where the path turns: lit in A for the fair, burned down in B', prop='candles', district=d))
    a(F('cemetery view', 'view', -51.6, 13.3, 'AB', 'the cemetery wall: the sunset side (overlook 5)', district=d))
    a(F('cliff stair view', 'view', -60.6, 1.5, 'AB', 'half way down the cliff stair: the sea, the caves below, the swell on the rocks', district=d))
    a(F('cave gulls', 'story', -61.2, -4.8, 'AB', 'gulls on the ledge by the cave mouth', prop='nest', district=d))
    a(F('cave mouth', 'view', -64.1, -9.8, 'B', 'the mouth of the sea caves: the open sea, the cliff stair above, the dark going in', district=d))
    a(F('crypt names', 'reward', -44.0, 9.7, 'B', 'the crypt: the island\'s names of that night written on the wall by those who sheltered, the ringer\'s among them', 'Q3', on='crypt',
        look='names', read='THE NAMES OF THAT NIGHT ARE WRITTEN ON THE WALL BY THOSE WHO SHELTERED HERE. THE RINGER\'S IS AMONG THEM.', district=d))
    a(F('crypt candles', 'story', -42.5, 9.6, 'B', 'candle ends on a ledge of the crypt, burned to their dishes', on='crypt', prop='candles', district=d))
    a(F('crypt coffins', 'story', -46.4, 8.0, 'B', 'stone coffins along the west wall of the crypt', on='crypt', prop='coffins', district=d))
    return f


def summit():
    """The lighthouse, the keeper's cottage and the bell stair (Q4, the finale), and the north lanes: the density of 7.12 for the last districts."""
    from .parts import lighthouse
    f = []
    a = f.append
    d = 'summit'
    lx, ly = lighthouse.keeper_things([])[1]
    B = spec.BELLSTAIR
    lxx, lyy = spec.LIGHTHOUSE
    a(F('oilskins', 'story', -4.57, 17.25, 'AB', "the keeper's oilskins on pegs by the door: yellow and wet (A), stiff and white with salt (B)", prop='oilskins', district=d))
    a(F('oil barrels', 'story', -7.1, 12.9, 'AB', 'barrels of lamp oil by the wall of the ground room (A: full; B: empty, the staves silvered)', prop='barrels', district=d))
    a(F('keeper supper', 'story', -5.1, 10.9, 'A', "the keeper's supper, left on the table: he went out in a hurry", prop='table_supper', plates=1, district=d))
    sx_, sy_, sz_ = lighthouse.stair_point(160.0, 1)
    a(F('stair view', 'view', sx_, sy_, 'AB', 'a window half way up the tower: the lanes and the church over the roofs', at=sz_, district=d))
    a(F('keeper log', 'clue', lx, ly, 'B', "the keeper's log, the last entry: he went down to look for the child, and did not light the lamp", 'Q4', on='lamp_room', district=d))
    a(F('great lamp', 'landmark', lxx, lyy, 'AB', 'the great lamp on the newel: dark, in both moments (the finale lights it)', on='lamp_room', over=1.9, district=d))
    a(F('gallery view', 'view', lxx + 3.0, lyy, 'AB', 'the gallery of the lighthouse: the whole island and the sea round it (the finale is seen from here)', on='lamp_room', district=d))
    a(F('chalk map', 'clue', 5.5, 7.3, 'A', "the child's room in the keeper's cottage: a chalk map on the wall marked ひみつきち (a hideout), the bell tower drawn on it", 'Q4',
        look='chalk map', read='A CHALK MAP ON THE WALL, MARKED HIDEOUT. THE BELL TOWER IS DRAWN ON IT, AND A STAIR BESIDE IT, AND A CROSS UNDER THE STAIR.', district=d))
    a(F('cottage table', 'story', 6.3, 9.0, 'A', 'a table in the cottage: two bowls, one barely touched', prop='table_supper', plates=2, district=d))   # 1 m clear of the north wall and the door's line: the way from the door to the chalk map
    a(F('cottage gulls', 'story', 6.0, 9.4, 'B', 'the roof half down: gulls nest in the rafters of the keeper\'s house', prop='nest', lift=spec.COTTAGE['wall'] + spec.TIE, district=d))   # on the second tie beam (q4.cottage)
    a(F('child lantern', 'clue', B['x'] + 0.2, B['crates'][0] - 0.6, 'A', "the child's paper lantern, gone out, at the foot of the crates (the thing `child's lantern`, parts/q4.py)", 'Q4', on='bell_cellar', district=d))
    a(F('crawl space', 'reward', B['x'] - 0.6, B['crates'][0] - 0.7, 'B', "the cellar under the bell stair, on the floor that the lantern holds: a blanket, chalk drawings, a lantern with its candle burnt out", 'Q4', on='bell_cellar',
        look='den', read='A BLANKET, SOME CHALK DRAWINGS OF A LIGHTHOUSE, AND A PAPER LANTERN WHOSE CANDLE HAS BURNED DOWN. THE CHILD WAS HERE, IN THE DARK.',
        after='lantern at the cellar', district=d))
    a(F('chalk 5', 'mark', B['x'], 16.2, 'AB', "the child's last chalk mark, on the wall of the bell stair: an arrow pointing down", 'Q4',
        look='chalk 5', read='CHALK ON THE WALL OF THE STAIR: AN ARROW POINTING DOWN, AND A SMALL LIGHT. THE TRAIL OF THE CHILD ENDS HERE.', district=d))
    a(F('chalk 3', 'mark', -33.9, 9.5, 'AB', "the child's third mark, on the bell tower's wall over the church square: the same house with a tower now", 'Q4',
        look='chalk 3', read='CHALK: THE LITTLE HOUSE, A BOAT, AND NOW A TOWER. THE CHILD WALKED THIS WAY.', district=d))
    a(F('chalk 4', 'mark', -53.8, 10.9, 'AB', "the child's fourth mark, on the cemetery wall: the tower with a stair and a small crossed-out door", 'Q4',
        look='chalk 4', read='CHALK ON THE CEMETERY WALL: THE TOWER, A STAIR, A DOOR CROSSED OUT. THE CHILD WAS LOOKING FOR A WAY IN.', district=d))
    # --- the north lanes: houses on the sea side, gardens and walls on the hill side, a well court, the lamps of those who stayed
    d = 'lanes'
    a(F('lane washing', 'story', 36.1, 24.5, 'A', 'washing hung across the lower north lane in the cool shade, a basket on the step', prop='washing_line', length=2.6, district=d))
    a(F('lane posts', 'story', 20.0, 37.5, 'B', 'the posts of the washing lines and the child\'s chalk marks on the wall (B)', prop='hooks_row', up=0.8, band=0.4, district=d))
    a(F('lane shrine', 'story', 6.1, 36.4, 'AB', 'a niche with a saint in the wall of the lower lane: a candle (A), a candle newly lit (B)', prop='shrine', district=d))
    a(F('north lane lamp', 'story', 19.6, 36.4, 'B', 'a lamp on a doorstep of the lower lane: someone stayed', prop='lamp_stand', district=d))
    a(F('well court', 'story', 8.6, 27.6, 'AB', 'the well court of the upper lane: a well with its bucket (A), dry, its bucket on the ground (B)', prop='well', district=d))
    a(F('well woman', 'person', 10.0, 28.5, 'A', 'a woman at the well, filling a jar for the night', prop='person', coat='woman', facing=4.1, read='THE WOMAN: THE WELL IS LOW TONIGHT. A STRANGE WIND FOR THE FAIR.', district=d))
    a(F('well bench', 'story', 7.2, 27.9, 'AB', 'a bench by the well, the roofs and the sea below', prop='bench', district=d))
    a(F('fallen rubble', 'story', -26.0, 41.4, 'B', 'the rubble of the fallen house, a child\'s toy boat on a stone', prop='stone_pile', district=d))
    a(F('arch washing', 'story', -17.0, -10.9, 'A', 'nets hung across the mule road below the bend, from wall to wall, to duck under', prop='nets_hung', span=3.0, district=d))
    a(F('keeper bench', 'story', -13.7, 26.2, 'A', "a bench half way up the keeper's timber stair, where he sat to rest his knees", prop='bench', district=d))
    a(F('north landing view', 'view', 4.3, 49.5, 'AB', 'the north landing: the whole north cliff in one view, the sea beyond', district=d))
    a(F('landing boat', 'story', 6.1, 51.2, 'B', "the keeper's boat, hauled up at the north landing: its ribs", prop='boat_ribs', district=d))
    return f


SOLID_PROPS = frozenset({'bench', 'stall', 'table_supper', 'barrels', 'trough', 'well', 'crates', 'brazier', 'altar', 'pews', 'coffins', 'ledger_desk'})      # (what is higher than a step: a pile of stones, a net and the rails of a cradle are walked over)


def beside_ways(finds, t):
    """The table of finds with every solid prop moved off the ways: a solid prop (a bench, a trough, a barrel) on a stair or a lane closes it to a body (the keeper's timber stair could not
    be climbed in A because the bench of `keeper bench` lay across it, a seat at the height of the chest). A prop that is nearer a way than half its width and a hand and a half (0.45 m) is
    moved sideways, to the side that has a floor at the height of its place (the ground of the land on the other side of the way may be a drop), to 0.9 m from the edge of the way. The wide
    ways that are plazas (the quay, the squares) and the ways that are not walked (underground) are not touched; a prop that is moved is settled again where it is put (`placed`)."""
    import dataclasses
    import numpy as np
    from . import terrain as T
    out = []
    for f in finds:
        if f.prop not in SOLID_PROPS or f.args.get('against_wall'):                       # (a desk against the wall of a passage is where it should be)
            out.append(f); continue
        xy = np.array(f.xy, float)
        for w in t['ways']:
            if w.get('underground') or w.get('plaza') or (w.get('flat') is not None and w['kind'] != 'street'):
                continue
            d = np.hypot(*(w['p'] - xy).T); i = int(d.argmin())
            if abs(float(w['z'][i]) - f.z) > 1.0 or d[i] >= w['w'] / 2 + 0.45:
                continue
            j = min(i + 1, len(w['p']) - 1); k = max(i - 1, 0)
            tv = w['p'][j] - w['p'][k]; tv = tv / max(np.linalg.norm(tv), 1e-9); nrm = np.array([-tv[1], tv[0]])
            best = None
            for sg in (1, -1):
                q = w['p'][i] + nrm * sg * (w['w'] / 2 + 0.9)
                iy, ix = T.cell(q[0], q[1])
                if not (0 <= ix < T.NX and 0 <= iy < T.NY) or not t['land'][iy, ix]:
                    continue
                gap = abs(float(t['Hc'][iy, ix]) - f.z)
                if best is None or gap < best[0]:
                    best = (gap, q)
            if best is not None and best[0] < 1.0:
                xy = best[1]
        out.append(dataclasses.replace(f, xy=(float(xy[0]), float(xy[1]))) if tuple(xy) != tuple(f.xy) else f)
    return out


def floor_under(t, blds, x, y):
    """The floor of the plan under (x, y), with what it is: the floor of the house that holds the point, else the way that does (the height along it there; two ways that cross
    at heights more than spec.FIND_REACH apart are a question the table must answer with `on`), else the drawn ground; None over the water."""
    from shapely.geometry import Point
    pt = Point(x, y)
    for b in blds:
        if b['poly'].contains(pt):
            return b['pad'], 'house ' + (b.get('tag') or b.get('row', ''))
    on = [(way_z(w, x, y), w['id']) for w in t['ways'] if not w.get('underground') and way_z(w, x, y) is not None]
    if on:
        zs = [z for z, _ in on]
        if max(zs) - min(zs) > spec.FIND_REACH:
            raise ValueError(f"({x:.1f}, {y:.1f}) is on ways at more than one height: " + ', '.join(f"{i} {z:.2f}" for z, i in on))
        return on[0][0], 'way ' + on[0][1]
    z = ground_at(t, x, y)
    return None if z is None else (z, 'ground')


def ground_at(t, x, y):
    """The drawn ground at (x, y) (not the height of its cell: at a terrace's edge they part by metres); None over the water."""
    from . import terrain as T
    iy, ix = T.cell(x, y)
    if 0 <= ix < T.NX and 0 <= iy < T.NY and t['land'][iy, ix]:
        return T.height_at(t['Hc'], x, y)
    return None


def way_z(w, x, y):
    """The height of way `w` at its point nearest (x, y), along the segment there; None when (x, y) is not on it (further than half its width from its line)."""
    import numpy as np
    p, z = w['p'], np.asarray(w['z'], float)
    if len(p) < 2:
        return None
    a, b = p[:-1], p[1:]
    ab = b - a
    s = np.clip(((np.array([x, y]) - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0.0, 1.0)
    d = np.hypot(*(a + ab * s[:, None] - np.array([x, y])).T)
    i = int(d.argmin())
    if d[i] > w['w'] / 2:
        return None
    return float(z[i] + (z[i + 1] - z[i]) * s[i])


def holder_z(f, t, blds):
    """The height of the floor that holds find `f` (its `on`, else the floor of the plan under its place); a name the island does not have stops the build."""
    if f.at is not None:
        return f.at
    if not f.on:
        under = floor_under(t, blds, *f.xy)
        if under is None:
            raise ValueError(f"find {f.id!r}: no floor of the plan under ({f.xy[0]:.1f}, {f.xy[1]:.1f}): name what holds it with `on`")
        return under[0]
    if f.on == 'ground':                                                    # the drawn ground, where a way passes over it on something else (the roofs of the sheds)
        z = ground_at(t, *f.xy)
        if z is None:
            raise ValueError(f"find {f.id!r}: no ground under it")
        return z
    kind, _, name = f.on.partition(':')
    if kind == 'roof':
        b = next((b for b in blds if b.get('tag') == name), None)
        if b is None:
            raise ValueError(f"find {f.id!r}: no house tagged {name!r}")
        return b['eave']
    if kind == 'way':
        w = next((w for w in t['ways'] if w['id'] == name), None)
        z = way_z(w, *f.xy) if w is not None else None
        if z is None:
            raise ValueError(f"find {f.id!r}: not on way {name!r}")
        return z
    if f.on not in spec.FLOORS:
        raise ValueError(f"find {f.id!r}: no floor {f.on!r} in spec.FLOORS")
    return spec.FLOORS[f.on]


def settle(finds, t, blds):
    """The table with the height of each find made from what holds it (holder_z), plus its `over`: a find has no height of its own, so a way or ground drawn again moves it with them."""
    import dataclasses
    return [dataclasses.replace(f, z=holder_z(f, t, blds) + f.over) for f in finds]


def placed(t, blds):
    """The table as the island is built with it: every find at the height of what holds it, and every solid prop moved off the ways and settled again where it was put
    (world.build_world keeps it as t['finds'])."""
    return settle(beside_ways(settle(all_finds(), t, blds), t), t, blds)


def all_finds():
    return harbour() + market() + church() + summit()
