"""What there is to find in the harbour and the market (docs/DESIGN.md 7.7, 9): the content of the harbour slice, as one table.

One row is one thing in one place, in the moments it is in. Its kind says how the game shows it:
    story     a scene made of props, with no text (9: nothing is told by text but the lines of the people, the marks they made and the notebook)
    view      a place to look out from (an overlook, 7.6)
    clue      a mark that is read (E), its line goes to the notebook page of its question (8)
    reward    a clue that is a reward of exploring (7.7): only on a way that is not the obvious one
    mark      a mark that a person left, read, and a line of the notebook
    landmark  a thing the picture of a question needs, which the game already has (the gate, the crane)
    way       a way made of things (the fair's crates; it is geometry, this row names it for the plan)
`prop` names the builder of island/parts/scenes.py; `look` what a mark is drawn as (island/parts/looks.py: on a wall or on its floor); `read` is the line of a mark, in English: it is the key of its Japanese in data/text_ja.tsv (tests/test_text.cpp).
Positions are in the plan of the island (x east, y north, z up): `q(x, d)` is the point of the quay `d` metres behind its edge over the water.
A row gives no height: a find stands on what holds it (`settle`, DESIGN 7.10). With no `on` that is the floor of the plan under its place: the floor of the house it is in, else
the way it is on, else the drawn ground. `on` names any other floor: 'roof:<tag>' the roof of a house, 'way:<id>' one way where two cross, or a floor of spec.FLOORS (the mole, the
upper hall, the belfry); `over` lifts it from that floor (a box on a table). So when the ground or a way is drawn again, the finds go with it.
"""
import math
from dataclasses import dataclass, field

from . import land, spec
from .terrain import quay_face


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
    alone: bool = False             # its prop is there in its moments and in no other (a prop of A is else of the island, which is the same in the storm night)
    z: float = None                 # the height of its floor, made by `settle`


THREADS = {'aerial': '8.8', 'sea watch': '8.9', 'stair': '8.10', 'family': '8.11'}       # the four threads, by their section of DESIGN
THREAD = {'Q2': 'stair', 'Q4': 'family'}        # a clue's `question` (its notebook page in the town file) -> its thread
CLUES = ('clue', 'reward', 'mark')              # the kinds that are read into the notebook


def clues(finds):
    """(id, thread, district) of every clue of the table: its two tags (DESIGN 7.10)."""
    return [(f.id, THREAD[f.question], f.district) for f in finds if f.kind in CLUES]


def F(id_, kind, x, y, moments='AB', desc='', question='', prop='', read='', after='', district='harbour', on='', over=0.0, alone=False, **args):
    return Find(id_, kind, (float(x), float(y)), moments, desc, question, prop, args, read, after, district, on, float(over), alone)


def harbour():
    f = []
    a = f.append
    # ---- the pier and the mole: the mole is the first place that is seen and not reached
    a(F('fair boats', 'story', 9.9, -35.6, 'A', "the fair's boats moored along the pier, a net half mended on its deck", prop='net_mender'))
    a(F('mole lanterns', 'story', -9.0, -44.3, 'A', "the fair's paper lanterns along the mole", on='mole', prop='paper_lanterns', length=18.0))
    a(F('mole view', 'view', 20.0, -44.7, 'AB', 'the whole town from the mole: harbour, market, lanes, the bell tower and the lighthouse', on='mole'))
    a(F('mole lamp', 'story', 33.0, -42.1, 'AB', 'the harbour lamp half way along the mole: lit in A, its glass broken in B', on='mole', prop='mole_lamp'))
    # ---- the quay: the fair in A, its marks in B
    a(F('quay stall w', 'story', *q(-14.3, 5.3), 'A', "a stall of the fair being packed, a child asleep on the crates", prop='stall', goods='fish', awning='red', foot=-1, alone=True))
    a(F('quay stall m', 'story', *q(31.0, 5.3), 'A', 'a stall: fried fish, a lantern, a cat', prop='stall', goods='fried', awning='blue', foot=1, alone=True))
    a(F('quay stall e', 'story', *q(20.5, 5.3), 'A', 'a stall of nets and floats', prop='stall', goods='nets', awning='gold', foot=1, alone=True))
    # what the wave left of the three stalls and of the barrels, in the storm night alone: the shore of the quay is where the boat lies thrown on the stones
    a(F('quay wreck w', 'story', *q(-14.3, 5.3), 'B', 'the fish stall, its counter thrown on its back against the wall, its awning down, the trays in a line where the water left them', prop='stall_wreck', goods='fish', awning='red', alone=True))
    a(F('quay wreck m', 'story', *q(31.0, 5.3), 'B', 'the stall of fried fish, thrown down, its pan and plates gone', prop='stall_wreck', goods='fried', awning='blue', alone=True))
    a(F('quay wreck e', 'story', *q(20.5, 5.3), 'B', 'the stall of nets and floats: the counter on its back, its nets round it', prop='stall_wreck', goods='nets', awning='gold', alone=True))
    a(F('quay barrels', 'story', *q(39.4, 2.1), 'A', 'barrels of the fair, set down by the crane', prop='barrels', alone=True))
    a(F('quay barrels night', 'story', *q(38.5, 5.7), 'B', 'one of the barrels, on its side against the wall; the sea has the others', prop='barrel_down', alone=True))
    # ---- the west quay: the lock keeper, the gate, the hut
    a(F('waiting boats', 'story', *q(-16.0, 1.6), 'AB', 'three rings for the lines of boats in the stone of the west quay', prop='rings'))
    a(F('hut supper', 'story', -27.0, -23.0, 'A', "the lock keeper's supper on the table, a second chair pulled out", prop='table_supper', plates=2))
    # ---- the harbour office
    a(F('office stove', 'story', 4.2, -13.0, 'AB', 'the stove of the ground floor (a solid of solids/office.py, drawn by art/harbour/office.py): a kettle on it (A), rusted, the kettle gone (B)'))
    a(F('office press', 'story', 2.9, -12.6, 'AB', 'the tall press on the north wall of the ground floor, too heavy for the storm (the cupboard of solids/office.py, drawn by art/harbour/office.py)'))
    # ---- the corner house: a roof terrace in A, a ruin that is walked in B
    a(F('corner garden', 'story', -4.95, -13.9, 'A', 'a roof garden: basil in pots, a washing line, an old man and his chair', on='roof:corner', prop='planters', wild=False))
    a(F('corner supper', 'story', -4.95, -17.2, 'AB', 'a table laid for three over the harbour, to see the lights of the festival from: the family never sat down', on='roof:corner', prop='table_supper', plates=3, candle=False))
    a(F('corner lamp', 'story', -4.35, -20.7, 'AB', 'a lantern on the quay beside the door of the corner house, lit by someone who stayed', prop='lamp_stand'))
    # ---- the sheds and the roof by the sea stair: the roofs are the second street
    a(F('crates', 'way', 34.6, -26.4, 'A', "the fair's crates, landed by the crane", on='crate'))
    a(F('shed roofs view', 'view', 32.7, -19.0, 'AB', 'the whole harbour from the roofs of the sheds (overlook 2)', on='roof:shed2'))
    a(F('shed rope', 'story', 34.5, -17.0, 'AB', 'a coil of tarred rope', on='roof:shed3', prop='rope_coil'))
    a(F('sea roof view', 'view', 20.3, -11.4, 'AB', 'the sea stair from above, the market terrace and the clock of the hall', on='roof:sea_roof'))
    a(F('sea roof garden', 'story', 20.3, -13.2, 'AB', 'a bench, a telescope on a post, planters (A); the same, wild (B)', on='roof:sea_roof', prop='planters', wild=None))
    a(F('sea roof bench', 'story', 21.6, -12.0, 'AB', 'a bench facing the stair', on='roof:sea_roof', prop='bench', against_wall=True))
    # ---- the slipway, the crane, the east
    a(F('slip', 'story', 41.7, -30.6, 'AB', "the old cradle: its rails running into the water", prop='cradle'))
    a(F('crane', 'landmark', 37.4, -26.2, 'AB', 'the crane of the slipway'))
    a(F('east stair cat', 'story', 42.0, -23.4, 'AB', 'the lamp at the foot of the east stair: a cat on the step (A); its saucer (B)', prop='cat_saucer'))
    # ---- the warehouse lane
    a(F('warehouse doors', 'story', 40.0, -9.3, 'AB', 'barrels of the fair (A); the doors burst by the sea, salt on the stone (B)', prop='barrels'))
    a(F('mule trough', 'story', -12.5, -8.7, 'AB', 'a trough and a ring for the mules against the bank: the mule road begins', prop='trough', against_wall=True, over=-0.05))
    return f


def market():
    f = []
    a = f.append
    d = 'market'
    a(F('stair head', 'view', 15.0, -9.4, 'AB', 'the harbour and the sea through the gap of the stair, the lighthouse above (overlook 1)', on='way:seastair', district=d))
    a(F('stone pile', 'story', 24.0, -8.4, 'A', "the mason's pile of cut stone", question='Q2', prop='stone_pile', district=d))
    a(F('apple stack', 'story', 21.9, -8.9, 'A', "a crate of the fair's apples", on='square', question='Q2', prop='crates', district=d))
    a(F('prop stub', 'clue', 28.28, -4.46, 'B', 'the broken stub of the timber prop under the fallen lintel, there while the stair is down', 'Q2', look='stub',
        read='A STUB OF TIMBER: THE PROP THAT HELD THE LINTEL. IT WAS ONLY EVER A STICK.', after='!lintel block', district=d))
    a(F('hall arch', 'clue', 16.8, -4.3, 'B', 'a tablet on the pier of the arch of the market hall, seen from the head of the stair: its lintel on a stone pier, standing', 'Q2', look='plaque', proud=0.3, read='THE HALL ARCH: ITS LINTEL ON A PIER OF STONE. IT STILL STANDS.', district=d))
    a(F('ledgers', 'story', *spec.HALL_COUNTER, 'AB', 'the market ledgers on the counter, against the wall of the passage', prop='ledger_desk', ang=1.5708, against_wall=True, district=d))
    a(F('loggia view', 'view', 15.0, -2.2, 'AB', 'the loggia: the square, the harbour and the buried stair across it (the reveal of Q2)', on='hall_upper', district=d))
    a(F('hall table', 'story', 10.6, -0.8, 'A', "the fair committee's table and its accounts, a lantern, a half-eaten supper", on='hall_upper', prop='table_supper', plates=3, papers=True, district=d))
    a(F('hall clock', 'landmark', 15.0, 2.2, 'AB', 'the clock of the hall, stopped (B)', on='hall_upper', district=d))
    a(F('hall shrine', 'story', 13.2, 7.6, 'AB', 'a shrine at the high wall of the hall lane: a candle (A), a candle still, newly lit (B)', prop='shrine', face=(0.287, -0.958), district=d))
    a(F('orchard bench', 'story', 36.5, 4.3, 'AB', 'the bench at the end of the hall lane where the olive pickers rest, with the sea before it', prop='bench', facing=0.0, district=d))
    a(F('apple crate', 'story', 6.7, 5.7, 'A', 'the crate of apples somebody carries up to the fair, put down by the wall (data/left.tsv)', district=d))
    a(F('orchard ladders', 'story', 39.6, -7.0, 'A', "olive pickers' ladders and baskets", on='orchard1', prop='ladders_baskets', district=d))
    a(F('mason wall', 'reward', 40.0, -2.4, 'B', "the mason's stone garden wall, standing, his mark cut in its cap", 'Q2', on='orchard2', look='cap stone', read="THE MASON'S WALL HOLDS. HIS MARK IS ON THE CAP: A SQUARE WITH A CROSS. HE BUILT WELL.", district=d))
    a(F('orchard view', 'view', 40.0, 0.8, 'AB', 'the top of the orchard: the east cove and the sea', on='orchard3', district=d))
    a(F('niche', 'story', -9.3, -6.2, 'AB', 'a niche with a candle at the first turn of the west steps, over the net-loft passage', prop='shrine', face=(0.0, -1.0), district=d))
    return f


def church():
    f = []
    a = f.append
    d = 'church'
    a(F('tally', 'story', -38.8, 7.9, 'AB', 'the ringer\'s tally on the wall: a stroke for every bell he rang', prop='tally', district=d))
    a(F('belfry view', 'view', -37.0, 9.5, 'AB', 'the belfry: the whole island from the bell, in every direction (the best view of the game)', on='belfry', district=d))
    a(F('bell', 'landmark', -37.0, 9.5, 'AB', 'the bell, whole, hanging in its tower: it rings once at noon (DESIGN 3.12)', on='belfry', over=0.7, district=d))
    a(F('pews', 'story', -47.0, 4.0, 'AB', 'the benches of the nave', prop='pews', district=d))
    a(F('pew garlands', 'story', -46.0, 4.0, 'A', 'a garland of the fair on the end of every bench, at the aisle', prop='pew_garlands', alone=True, district=d))
    a(F('garland bench', 'story', -30.15, 1.62, 'A', 'a bench under the tree of the square where the garlands are made: two are done, the last is begun, and a hat holds the place', prop='garland_bench', facing=4.02, alone=True, district=d))
    a(F('altar', 'story', -52.2, 5.0, 'AB', 'the altar: a cloth and two candles; in B the cloth grey with damp', prop='altar', district=d))
    a(F('mule bells', 'story', -34.9, -13.6, 'AB', 'a trough and a ring in the court of the mule road, a bell on a post for the mules', prop='trough', district=d))
    a(F('mule bend view', 'view', -24.4, -11.8, 'AB', 'the climb of the mule road under its court: the harbour far below, the sea and the cliff of the headland ahead', district=d))
    a(F('mule shrine', 'story', -28.17, -3.62, 'AB', 'a shrine against the bank beside the mule road, half way from the court to the church road: a candle, a ribbon, a coin', prop='shrine', face=(0.5, -0.866), district=d))
    a(F('road bench', 'story', -26.4, 5.6, 'AB', 'a bench at the last bend before the square, facing the sea', prop='bench', facing=0.58, district=d))
    a(F('grave candles', 'story', -54.7, 10.3, 'AB', 'candles on the ledge of the cemetery wall, where the path turns: lit in A for the fair, burned down in B', prop='candles', district=d))
    a(F('cliff gull', 'story', -57.3, -7.5, 'A', 'a gull on the wall at the corner of a landing of the cliff stair, over the sea (data/animals.tsv)', district=d))
    a(F('cemetery view', 'view', -51.6, 13.3, 'AB', 'the cemetery wall: the sunset side', district=d))
    a(F('cliff stair view', 'view', -62.6, -1.4, 'AB', 'half way down the cliff stair: the sea, the rocks below, the swell on them', district=d))
    return f


def summit():
    """The lighthouse, the keeper's cottage and the bell stair (Q4, the finale), and the north lanes: the density of 7.12 for the last districts."""
    from .parts import lighthouse
    from .solids import beacon
    f = []
    a = f.append
    d = 'summit'
    lx, ly = lighthouse.keeper_things([])[1]
    lxx, lyy = spec.LIGHTHOUSE
    hang = (lighthouse.radius(1.72) - spec.LIGHT['wall']) * math.cos(math.pi / 18)               # the wall's inner side at the pegs: the middle of one of its 18 flat sides, 1.2 m wide
    a(F('oilskins', 'story', lxx + 0.5 * hang, lyy + math.sin(math.radians(60.0)) * hang, 'AB', "the keeper's oilskins on pegs by the door: yellow and wet (A), stiff and white with salt (B)", prop='oilskins', ang=math.radians(-30.0), district=d))
    a(F('oil barrels', 'story', -5.75, 15.60, 'AB', 'barrels of lamp oil by the wall of the ground room (A: full; B: empty, the staves silvered)', prop='barrels', district=d))
    a(F('keeper work', 'story', -5.82, 11.68, 'A', "the keeper's bench: a hand lamp taken apart to be cleaned, his stool pushed back", prop='lamp_bench', ang=math.radians(142.0), district=d))
    vx, vy = spec.KEEPER['view']
    a(F('keeper window', 'view', lxx + vx, lyy + vy, 'AB', "the south window of the keeper's room: the harbour far below", on='keeper_room', district=d))
    a(F('keeper log', 'clue', lx, ly, 'B', "Teru's log, the last line: he went down to look for Sora (8.11)", 'Q4', on='lamp_room', district=d))
    a(F('great lamp', 'landmark', lxx, lyy, 'AB', 'the great lamp on its stand', on='lamp_room', over=round(sum(spec.LAMP['rings'][3][:2]) / 2, 2), district=d))
    a(F('gallery view', 'view', lxx + 3.0, lyy, 'AB', 'the gallery of the lighthouse: the whole island and the sea round it (the finale is seen from here)', on='lamp_room', district=d))
    sx, sy = beacon.tower_at(spec.BEACON['walk'][0], spec.BEACON['stair']['end'] + 12.0, 0.0)[:2]
    a(F('beacon landing', 'view', sx, sy, 'AB', 'the landing before the oil store: the sea in the west, the road, the lanes and the harbour far below', on='beacon_landing', district=d))
    a(F('cottage table', 'story', 5.95, 7.75, 'A', 'a table in the cottage: two bowls, one barely touched, a third chair pushed in', prop='table_supper', plates=2, laid=False, spare=(0.46, 0.50), district=d))   # under the window that the door looks at
    # --- the north lanes: houses on the sea side, gardens and walls on the hill side, a well court, the lamps of those who stayed
    d = 'lanes'
    a(F('lane shrine', 'story', 16.6, 34.6, 'AB', 'a niche with a saint at the south wall of the lower court: a candle (A), a candle newly lit (B)', prop='shrine', face=(0.0, 1.0), district=d))
    a(F('well court', 'story', 8.6, 27.6, 'AB', 'the well court of the upper lane: a well with its bucket (A), dry, its bucket on the ground (B)', prop='well', district=d))
    a(F('well bench', 'story', 10.6, 27.9, 'AB', 'a bench by the well, the roofs and the sea below', prop='bench', district=d))
    a(F('keeper bench', 'story', *stair_seat(), 'A', "a bench half way up the keeper's timber stair, where he sat to rest his knees", prop='bench', alone=True, facing=land.STAIR_SEAT['facing'], district=d))
    a(F('keeper bench night', 'story', *spec.NIGHT_BENCH['at'], 'B', 'the same bench, blown down to the upper north lane and still upright', on='way:northup', prop='bench', alone=True,
        facing=spec.NIGHT_BENCH['facing'], district=d))
    a(F('north landing view', 'view', 4.3, 49.5, 'AB', 'the north landing: the whole north cliff in one view, the sea beyond', district=d))
    return f


SOLID_PROPS = frozenset({'bench', 'stall', 'table_supper', 'barrels', 'trough', 'well', 'crates', 'altar', 'pews', 'ledger_desk'})      # (what is higher than a step: a pile of stones, a net and the rails of a cradle are walked over)


def stair_seat():
    """Where the father's bench stands on its shelf beside the keeper's stair (land.STAIR_SEAT): at the back of it, so that a body passes before the seat."""
    k = land.STAIR_SEAT
    return k['at'][0] - k['back'] * math.sin(k['facing']), k['at'][1] + k['back'] * math.cos(k['facing'])


def beside_ways(finds, t):
    """The table of finds with every solid prop moved off the ways: a solid prop (a bench, a trough, a barrel) on a stair or a lane closes it to a body (the keeper's timber stair could not
    be climbed in A because the bench of `keeper bench` lay across it, a seat at the height of the chest). A prop that is nearer a way than half its width and a hand and a half (0.45 m) is
    moved sideways, to the side that has a floor at the height of its place (the ground of the land on the other side of the way may be a drop), to 0.9 m from the edge of the way. The wide
    ways that are plazas (the quay, the squares) are not touched; a prop that is moved is settled again where it is put (`placed`). A prop that the table puts
    on a way by name (`on`: the keeper's bench in the storm night) stays there: a test holds the way free beside it."""
    import dataclasses
    import numpy as np
    from . import terrain as T
    out = []
    for f in finds:
        if f.prop not in SOLID_PROPS or f.args.get('against_wall') or f.on.startswith('way:'):                       # (a desk against the wall of a passage is where it should be)
            out.append(f); continue
        xy = np.array(f.xy, float)
        for w in t['ways']:
            if w.get('plaza') or (w.get('flat') is not None and w['kind'] != 'street'):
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
    on = [(way_z(w, x, y), w['id']) for w in t['ways'] if way_z(w, x, y) is not None]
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


def wayside():
    """The shrines of spec.WAYSIDE: whoever stands where two ways meet in the storm night sees the candle of the next (DESIGN 6.11; sight.unlit_junctions asks it)."""
    return [F(name, 'story', x, y, 'AB', 'a wayside shrine, its candle lit for the storm night alone', prop='shrine', face=(fx, fy), dark=('noon', 'evening', 'festival'), district=district)
            for name, x, y, fx, fy, district in spec.WAYSIDE]


def all_finds():
    return harbour() + market() + church() + summit() + wayside()
