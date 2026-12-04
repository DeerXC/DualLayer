"""What there is to find in the harbour and the market (docs/DESIGN.md 7.7, 9): the content of the slice of map v5, as one table.

One row is one thing in one place, in the moments it is in. Its kind says how the game shows it:
    story     a scene made of props, with no text (9: nothing is told by text but the lines of the people, the marks they made and the notebook)
    person    a figure that stands in A
    view      an overlook: standing there reveals the map round it (scene/MapMemory.h)
    clue      a mark that is read (E), its line goes to the notebook page of its question (8)
    reward    a clue that is a reward of exploring (7.7): only on a way that is not the obvious one
    mark      a mark of the child (8.5) or of a person, read, and a line of the notebook of Q4
    landmark  a thing the picture of a question needs, which the game already has (the gate, the crane)
    way       a way that only one moment has (it is geometry; this row names it for the plan)
    act       a thing that is done in A (the game already has them: Q1, T2)
`prop` names the builder of island/parts/scenes.py; `read` is the line of a mark (capitals: the font has no more, KI-40; the Japanese of the design waits for its font).
Positions are in the plan of the island (x east, y north, z up): `q(x, d)` is the point of the quay `d` metres behind its edge over the water.
"""
from dataclasses import dataclass, field

from .terrain import quay_face


def q(x, d):
    """(x, y) on the quay, d metres behind its front edge (the quay is 6.7 m wide)."""
    return x, quay_face(x) + d


@dataclass
class Find:
    id: str
    kind: str
    xy: tuple
    z: float
    moments: str = 'AB'
    desc: str = ''                  # the author's description, for the plan and the notebook of the design
    question: str = ''
    prop: str = ''
    args: dict = field(default_factory=dict)
    read: str = ''
    after: str = ''
    district: str = 'harbour'


def F(id_, kind, x, y, z, moments='AB', desc='', question='', prop='', read='', after='', district='harbour', **args):
    return Find(id_, kind, (float(x), float(y)), float(z), moments, desc, question, prop, args, read, after, district)


def harbour():
    f = []
    a = f.append
    # ---- the pier and the mole: the end of the pier is the first lesson of the lantern (T3), the mole the first place that is seen and not reached
    a(F('carving', 'clue', 9.2, -40.4, 1.0, 'A', 'carved on the last bollard (in B, read inside the circle of the lantern)', 'Q1'))
    a(F('raft boats', 'story', 9.3, -42.2, 1.2, 'A', "the fair's boats lashed together at the end of the pier, a net half mended", prop='net_mender'))
    a(F('fisherman', 'person', 7.5, -42.4, 1.2, 'A', 'the fisherman mending his net', prop='person', coat='fisher', facing=0.0))
    a(F('mole lanterns', 'story', -9.0, -44.3, 2.3, 'A', "the fair's paper lanterns along the mole", prop='paper_lanterns', length=18.0))
    a(F('mole gulls', 'story', -9.0, -44.3, 2.3, 'B', 'gulls nesting in the parapet of the mole', prop='nest'))
    a(F('mole view', 'view', 20.0, -44.7, 2.3, 'AB', 'the whole town from the mole: harbour, market, lanes, the bell tower and the lighthouse'))
    a(F('name board', 'clue', -22.6, -41.4, 2.3, 'B', "the Alba's name board, thrown onto the mole by the sea", 'Q1', read="A BOARD, SALT-WHITE: ALBA. THE PAINT OF HER NAME OUTLASTED HER."))
    a(F('mole boy', 'person', 46.0, -36.7, 2.3, 'A', 'a boy fishing off the mole, his line in the water', prop='person', coat='boy', facing=3.0))
    a(F('mole line', 'story', 46.0, -36.7, 2.3, 'B', 'his line, still tied to the ring, in the weed', prop='ring_line'))
    a(F('mole lamp', 'story', 33.0, -42.1, 2.3, 'AB', 'the harbour lamp half way along the mole: lit in A, its glass broken in B', prop='mole_lamp'))
    # ---- the quay: the fair in A, its marks in B
    a(F('quay stall w', 'story', *q(-17.0, 5.3), 1.0, 'A', "a stall of the fair being packed, a child asleep on the crates", prop='stall', awning='red'))
    a(F('quay stall m', 'story', *q(31.0, 5.3), 1.0, 'A', 'a stall: fried fish, a lantern, a cat', prop='stall', awning='blue'))
    a(F('quay stall e', 'story', *q(20.5, 5.3), 1.0, 'A', 'a stall of nets and floats', prop='stall', awning='gold'))
    a(F('fair crowd', 'person', *q(-14.0, 1.2), 1.0, 'A', 'two women at the rail, watching the shut gate', prop='person', coat='woman', facing=3.14))
    a(F('quay barrels', 'story', *q(36.2, 5.8), 1.0, 'AB', 'barrels of the fair (A); the same barrels, burst and white with salt (B)', prop='barrels'))
    a(F('quay pots', 'story', *q(-19.0, 5.6), 1.0, 'B', 'a quay garden: pots of herbs and a cat, kept by the people who stayed', prop='planters', wild=True))
    a(F('what lasts', 'story', 9.2, -31.0, 1.0, 'B', 'black piles stand, pale posts are stubs: what lasts (9.3)', prop='pile_marks'))
    # ---- the west quay: the lock keeper, the gate, the hut
    a(F('waiting boats', 'story', *q(-16.0, 1.6), 1.0, 'AB', "A: the fair's boats waiting inside the shut gate; B: their rings, empty", prop='rings'))
    a(F('hut supper', 'story', -27.0, -23.0, 1.6, 'A', "the lock keeper's supper on the table, Mira's chair pulled out", prop='table_supper', plates=2))
    a(F('hut shelf', 'story', -27.0, -23.0, 1.6, 'B', "his shelf of drowned things: a boot, a bottle, a child's shoe", prop='shelf'))
    a(F("alba's log", 'reward', -15.0, -30.95, 1.2, 'B', "the Alba's log on her deck, once the gate is open (the thing `alba's log`, parts/q1.py)", 'Q4', after='gate'))
    # ---- the harbour office
    a(F('order book', 'clue', 0.2, -13.0, 3.8, 'B', "the harbourmaster's order book, open at that night", 'Q1', read="ORDER BOOK: AFTER SUNSET THE SEA GATE IS SHUT. NO EXCEPTIONS. BY ORDER.", after='crate'))
    a(F('office stove', 'story', 4.2, -13.0, 1.0, 'AB', 'the stove of the office: a kettle (A), cold ashes and a mended chair (B)', prop='stove'))
    # ---- the corner house: a roof terrace in A, a ruin that is walked in B
    a(F('corner garden', 'story', -4.95, -13.9, 7.3, 'A', 'a roof garden: basil in pots, a washing line, an old man and his chair', prop='planters', wild=False))
    a(F('corner washing', 'story', -4.95, -12.0, 7.3, 'A', 'washing hung to dry in the evening wind', prop='washing_line', length=2.6))
    a(F('corner man', 'person', -4.3, -14.3, 7.3, 'A', 'an old man on the roof, a pipe, looking at the sea', prop='person', coat='elder', facing=-1.6))
    a(F('corner supper', 'story', -4.95, -13.0, 4.3, 'B', 'a table set for supper, under the tide line on the wall: the family never sat down', prop='table_supper', plates=3))
    a(F('corner lamp', 'story', -5.4, -12.7, 4.3, 'B', 'a lamp lit by someone who stayed', prop='lamp_stand'))
    a(F('corner ruin', 'way', -4.95, -19.5, 2.7, 'B', 'the corner house fell in: its rubble climbs to the first floor, its back wall to the lane'))
    # ---- the sheds and the roof by the sea stair: the roofs are the second street
    a(F('crates', 'way', 23.6, -21.0, 2.5, 'A', "the fair's crates, stacked to the roof of the first shed: the ladder of A"))
    a(F('crate marks', 'story', 25.0, -21.4, 1.0, 'B', 'pale stubs and rope ends where the crates stood: raw timber is gone in B (9.3)', prop='stubs'))
    a(F('empty hook', 'reward', 25.1, -13.8, 5.3, 'A', "Mira's empty hook beside her father's; her boots and bag gone from the net loft (the thing `net hook`, parts/q1.py)", 'Q1'))
    a(F('loft nets', 'story', 25.1, -15.0, 5.3, 'AB', 'nets drying across the loft (A); the rusted hooks and the tide line (B)', prop='loft_dressing'))
    a(F('shed roofs view', 'view', 31.5, -19.0, 5.3, 'AB', 'the whole harbour from the roofs of the sheds (overlook 2)'))
    a(F('shed rope', 'story', 34.5, -17.0, 5.3, 'AB', 'a coil of tarred rope (it lasts) beside a pale stub (rotted)', prop='rope_coil'))
    a(F('east shed', 'way', 36.2, -20.5, 3.0, 'B', 'the east shed fell in: its rubble is a ramp from the quay to the roofs'))
    a(F('east shed nest', 'story', 36.8, -15.6, 5.3, 'B', 'a bench and a brazier made of boat timber by the people who stayed', prop='brazier'))
    a(F('sea roof view', 'view', 20.3, -11.4, 7.2, 'AB', 'the sea stair from above, the market terrace and the clock of the hall'))
    a(F('sea roof garden', 'story', 20.3, -13.2, 7.2, 'AB', 'a bench, a telescope on a post, planters (A); the same, wild (B)', prop='planters', wild=None))
    a(F('sea roof bench', 'story', 21.6, -12.0, 7.2, 'AB', 'a bench facing the stair', prop='bench'))
    # ---- the slipway, the crane, the east
    a(F('slip', 'story', 41.7, -30.6, 1.0, 'AB', "the old cradle: the fair's crates (A), the rails running into the water (B)", prop='cradle'))
    a(F('crane', 'landmark', 38.4, -27.4, 1.0, 'AB', 'the crane of the slipway'))
    a(F('east stair cat', 'story', 42.0, -23.4, 1.0, 'AB', 'the lamp at the foot of the east stair: a cat on the step (A); its saucer (B)', prop='cat_saucer'))
    a(F('rocks cairn', 'story', 49.9, -0.4, 7.1, 'B', 'a cairn of beach stones with a ribbon on it, built by a child at low tide', prop='stone_pile'))
    a(F('tide pools', 'story', 53.2, -22.6, 2.0, 'B', 'tide pools, driftwood and the ribs of a boat on the rocks of the east cove', prop='boat_ribs'))
    a(F('east view', 'view', 52.2, -7.0, 3.8, 'B', "the east side of the island and the mainland's lighthouse across the water"))
    # ---- the warehouse lane
    a(F('lane nets', 'story', -10.0, -10.8, 7.1, 'A', "nets hung across the lane from wall to wall, drying: you duck under them", prop='nets_hung', span=3.0))
    a(F('lane hooks', 'story', -10.0, -10.8, 7.1, 'B', 'the rusted hooks of the nets and the tide line on the wall', prop='hooks_row'))
    a(F('chalk 1', 'mark', 4.6, -10.3, 7.3, 'AB', "the child's first chalk mark on the lane wall: a house with a ladder and a star", 'Q4', read="CHALK ON THE WALL: A SMALL HOUSE, A LADDER, A STAR. THE CHILD'S HAND."))
    a(F('lane lamp', 'story', 23.2, -8.9, 7.0, 'B', 'a lamp lit on a doorstep: the net mender lives here still', prop='lamp_stand'))
    a(F('warehouse doors', 'story', 40.0, -9.3, 6.1, 'AB', 'barrels of the fair (A); the doors burst by the sea, salt on the stone (B)', prop='barrels'))
    a(F('mule trough', 'story', -13.0, -11.6, 6.9, 'AB', 'a trough and a ring for the mules: the mule road begins', prop='trough'))
    return f


def market():
    f = []
    a = f.append
    d = 'market'
    a(F('stair head', 'view', 15.0, -9.4, 8.3, 'AB', 'the harbour and the sea through the gap of the stair, the lighthouse above (overlook 1)', district=d))
    a(F('keeper searching', 'person', 11.0, -5.2, 8.3, 'A', 'the lighthouse keeper looking for his child, a lantern in his hand', question='Q4', prop='person', coat='keeper', facing=2.4, district=d))
    a(F('mason', 'person', 25.2, -6.0, 8.3, 'A', 'the mason at the foot of the stall stair, his hand on the cracked lintel', question='Q2', prop='person', coat='mason', facing=-0.6, district=d))
    a(F('stone pile', 'story', 24.0, -8.4, 8.3, 'A', "the mason's pile of cut stone", question='Q2', prop='stone_pile', district=d))
    a(F('apple crates', 'story', 21.0, -8.5, 8.3, 'A', "a crate of the fair's apples", question='Q2', prop='crates', district=d))
    a(F('buried stair', 'landmark', 26.0, -5.2, 8.3, 'B', 'the stall stair filled to its vault: the picture of Q2', district=d))
    a(F('prop stub', 'clue', 25.9, -4.4, 8.3, 'B', 'the rotted stub of the timber prop under the fallen lintel', 'Q2', read='A STUB OF TIMBER, ROTTED THROUGH: THE PROP THAT HELD THE LINTEL. IT WAS ONLY EVER A STICK.', district=d))
    a(F('bunting hooks', 'story', 15.0, -6.8, 8.3, 'B', 'the hooks of the fair\'s bunting in the walls, a rag of it still', prop='hooks_row', district=d))
    a(F('hall arch', 'clue', 15.0, -2.6, 8.3, 'B', 'the arch of the market hall: its lintel on a stone pier, standing', 'Q2', read='THE HALL ARCH: ITS LINTEL ON A PIER OF STONE. IT HAS STOOD TWELVE YEARS.', district=d))
    a(F('ledgers', 'story', 13.9, 0.2, 8.3, 'AB', 'the market ledgers on the counter, against the wall of the passage', prop='ledger_desk', ang=1.5708, district=d))
    a(F('loggia view', 'view', 15.0, -2.2, 15.6, 'AB', 'the loggia: the square, the harbour and the buried stair across it (the reveal of Q2)', district=d))
    a(F('hall table', 'story', 10.0, 0.6, 15.6, 'A', "the fair committee's table and its accounts, a lantern, a half-eaten supper", prop='table_supper', plates=3, district=d))
    a(F('hall pigeons', 'story', 10.0, 0.6, 15.6, 'B', 'pigeons in the rafters, a table gone to splinters', prop='nest', district=d))
    a(F('hall clock', 'landmark', 15.0, 2.2, 15.6, 'AB', 'the clock of the hall, stopped (B)', district=d))
    a(F('hall shrine', 'story', 10.5, 5.3, 15.5, 'AB', 'a shrine in the wall of the hall lane: a candle (A), a candle still, newly lit (B)', prop='shrine', district=d))
    a(F('lemon tree', 'story', 29.5, 5.0, 13.5, 'B', 'a lemon tree grown through the roof of a house, fruit on it', prop='lemon_tree', district=d))
    a(F('chalk 2', 'mark', 23.5, 5.0, 16.0, 'AB', "the child's second mark: the same house, now with a boat", 'Q4', read='CHALK: THE SAME LITTLE HOUSE, AND NOW A BOAT BESIDE IT. THE CHILD WAS HERE.', district=d))
    a(F('orchard ladders', 'story', 39.6, -7.0, 7.7, 'A', "olive pickers' ladders and baskets", prop='ladders_baskets', district=d))
    a(F('orchard wild', 'story', 39.6, -7.0, 7.7, 'B', 'wild grass, a ladder fallen, a basket green with moss', prop='ladders_baskets', wild=True, district=d))
    a(F('mason wall', 'reward', 40.0, -2.4, 9.4, 'B', "the mason's stone garden wall, standing, his mark cut in its cap", 'Q2', read="THE MASON'S WALL HOLDS. HIS MARK IS ON THE CAP: A SQUARE WITH A CROSS. HE BUILT WELL.", district=d))
    a(F('orchard view', 'view', 40.0, 0.8, 11.1, 'AB', 'the top of the orchard: the east cove and the sea', district=d))
    a(F('market shop sign', 'story', 0.2, -5.6, 9.9, 'B', "a shop sign in the rubble of the fallen house of the market", prop='sign', district=d))
    a(F('niche', 'story', -6.4, -6.6, 9.6, 'AB', 'a niche with a candle half way up the west steps', prop='shrine', district=d))
    a(F('orchard gate', 'story', 35.9, -2.4, 9.4, 'AB', 'a gate into the orchard: open (A), off its hinges (B)', prop='gate', district=d))
    return f


def all_finds():
    return harbour() + market()
