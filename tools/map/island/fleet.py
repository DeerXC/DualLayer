"""The fishing boats of the harbour (docs/DESIGN.md 6.5; parts/boats.py): how they are built and what tells one from the next. Their size is spec.BOAT, their berths parts/harbour.py's.

UNITS: metres; colours sRGB; `t` along a hull from the stern (-1) to the bow (1).
"""

# `seams`: the edges of the strakes on a section, (part of the half-beam, part of the height: 1 the gunwale, 0 the waterline, -1 the keel); the first `dry` stand `lap` proud of the one below; from strake `boot` on
# the hull has the colour of its bottom. `flare`: how much sharper the bow is at the keel. The rail lies `rail` wide on the gunwale, the `rub` runs under the sheer strake; the `stem` is so thick, stands `stem_out`
# before the planks and its `head` over the rail. The `ribs` (the first, one every so far), the foredeck from `deck_at`, the `thwarts`; so many bottom `boards` along `boards_to`; `mast` and `yard` (its two ends) in the
# boat's own frame.
YARD = dict(stations=14, seams=((1.0, 1.0), (0.995, 0.64), (0.99, 0.36), (0.975, 0.10), (0.95, -0.14), (0.88, -0.46), (0.52, -0.84), (0.0, -1.0)), dry=5, boot=4, flare=0.42, lap=0.018,
            rail=0.085, rail_thick=0.035, rub=0.03, stem=0.09, stem_out=0.05, head=0.20, ribs=(-0.86, 0.165), deck_at=0.571, thwarts=(-0.02, 0.36), boards=5, boards_to=(-0.98, -0.55, 0.0, 0.32, 0.56),
            mast=0.9, yard=((2.15, 0.10, 1.35), (-1.75, 0.10, 3.45)))

WOOD, BARE = (0.62, 0.47, 0.32), (0.70, 0.56, 0.39)
CREAM, TEAL, OCHRE, RED, BLUE, GREEN = (0.90, 0.86, 0.76), (0.24, 0.47, 0.50), (0.84, 0.62, 0.28), (0.68, 0.27, 0.20), (0.22, 0.38, 0.56), (0.28, 0.46, 0.36)
BASE = dict(hull=CREAM, boot=(0.42, 0.20, 0.16), rail=(0.50, 0.33, 0.21), stem=(0.46, 0.30, 0.19), inside=(0.58, 0.70, 0.68), boards=(0.54, 0.47, 0.39), deck=(0.68, 0.54, 0.38), bench=(0.62, 0.54, 0.42),
             spar=(0.74, 0.56, 0.36), sail=(0.86, 0.79, 0.66), net=(0.50, 0.31, 0.22), cork=(0.80, 0.58, 0.34), box=(0.56, 0.52, 0.44), crate=(0.72, 0.56, 0.36), bare=BARE, kind='sail', rig='yard', anchor=True, yard=(0.0, 0.0), cargo='net', ink=(0.20, 0.24, 0.30), tyres=((-0.35, 1), (0.25, 1)))
# the loads: things and where they stand in the boat (u, v), then what the thing takes (parts/boats.py stow): a net's half length, half width and height, the turn of a crate, how many pots or floats, the radius of a tub or a coil,
# the side the oars lie on
CARGO = dict(net=(('engine', -0.56, 0.0), ('net', -1.50, 0.0, 0.46, 0.50, 0.30), ('fish', 0.32, 0.28, 0.12), ('crate', 0.32, -0.27, -0.2), ('oars', -1)),
             pots=(('engine', -1.30, 0.0), ('pots', -0.62, 0.16, 4), ('pots', 0.27, 0.0, 6), ('coil', -0.35, -0.36, 0.17), ('oars', 1)),
             lines=(('engine', -0.62, 0.0), ('tub', -1.32, 0.24, 0.24), ('tub', -1.72, -0.18, 0.22), ('fish', 0.30, -0.30, 1.5), ('floats', 0.42, 0.22, 6)),
             haul=(('winch', 0.52, 0.0), ('net', 0.10, 0.14, 0.34, 0.42, 0.28), ('fish', -0.42, -0.36, 0.1)), squid=(('tub', -0.95, -0.16, 0.22), ('floats', -0.98, 0.30, 4), ('net', 0.02, 0.0, 0.30, 0.36, 0.20), ('oars', 1), ('oars', -1)))

# the kinds of hull: how each is built, and what of spec.BOAT it has otherwise. A `sail` boat carries a slanting yard; a `cabin` boat a little wheelhouse (from u to u, half as wide, its top) and a derrick; a `skiff` is
# shorter and lower, without a mast, with lamps over the stern that call the squid
KINDS = dict(sail=(YARD, {}), cabin=(dict(YARD, cabin=((-1.72, -0.72), 0.48, 1.62), thwarts=(-0.20, 0.36), head=0.26), dict(mast=3.2)),
             skiff=(dict(YARD, thwarts=(-0.30, 0.22), deck_at=0.64, boards=4, boards_to=(-0.98, -0.55, 0.0, 0.32, 0.62), lamps=True), dict(length=4.3, beam=1.56, depth=0.80, bow=0.24)))
# the boats of the stage and of its public as the storm leaves them (spec.STAGE_STORM): the same hull with timbers so many times as thick, each strake under the sheer `split` in so many, since the boats are as much deeper, a thwart where a mast goes through
LOST = dict(timber=1.6, thwarts=(-0.42, 0.21), split=2)
# a name on the bow: its middle u, how high its foot (a part of the gunwale), the size of a letter, how far over the planks
NAME = dict(u=1.32, up=0.30, size=0.155, proud=0.022)

# what each boat has of its own, by its number (harbour.BOAT_SPOTS, then spec.FAIR_BOATS). `rig`: a yard with its sail, a derrick, the mast alone or none; `anchor`: a line from the bow into the water, which the two at the pier do without; 0, 1, 2 and 7 keep a mast, since their lamps hang there when they are
# called back (spec.BERTHS, data/ending.tsv boat_lamp)
_GREY_NET = (0.33, 0.46, 0.42)
_CABIN = dict(kind='cabin', rig='derrick', cargo='haul', house=CREAM, roof=TEAL, trim=(0.92, 0.90, 0.84))
_SKIFF = dict(kind='skiff', rig=None, cargo='squid', tyres=((-0.1, 1),))
LOOKS = [dict(BASE, seed=k, **own) for k, own in enumerate((
    dict(name='ハマ丸', sheer=RED, cargo='pots', yard=(0.0, -0.5), tyres=((-0.5, 1),)),
    dict(_CABIN, name='ナミ丸', sheer=BLUE, patch=(-1, 1, 3, 6)),
    dict(name='オキ丸', hull=TEAL, sheer=CREAM, net=_GREY_NET, ink=CREAM),
    dict(_CABIN, name='イソ丸', hull=(0.72, 0.78, 0.70), sheer=GREEN, roof=GREEN, house=(0.86, 0.80, 0.66), net=_GREY_NET, inside=(0.76, 0.66, 0.48), tyres=((0.1, 1),)),
    dict(name='ツバメ丸', sheer=OCHRE, cargo='lines', yard=(0.1, -0.7), tyres=((0.0, 1), (-0.6, -1))),
    dict(_SKIFF, name='', hull=(0.72, 0.36, 0.26), sheer=CREAM),
    dict(name='ミサキ丸', sheer=BLUE, yard=(0.1, -0.35)),
    dict(_CABIN, name='シオ丸', sheer=TEAL, roof=(0.62, 0.30, 0.22), tyres=((-0.1, 1), (-0.1, -1))),
    dict(name='マツ丸', hull=BLUE, sheer=CREAM, cargo='pots', ink=CREAM),
    dict(_SKIFF, name='', sheer=RED, net=_GREY_NET),
    dict(name='ハト丸', anchor=False, sheer=TEAL, net=_GREY_NET, rig='mast', patch=(1, 1, 4, 7), tyres=((-0.35, -1), (0.25, -1))),
    dict(name='ミナト丸', anchor=False, hull=(0.80, 0.60, 0.30), sheer=(0.52, 0.24, 0.17), cargo='pots', rig='mast', tyres=((-0.35, -1), (0.25, -1)))))]

# ---------------------------------------------------------------------------------------------------- the ferry (docs/DESIGN.md 5.1; parts/ferry.py; her berths and main measures: spec.DAY_FERRY)
# How she is built: the stern drawn in by `tuck` of the half-beam and `round` metres of it a curve, overhanging the water by `counter`; the bow at the keel narrower by `flare`; the rubbing strake `rub` proud and
# `rub_high`; so many `planks` on the deck. What is on her: the `name` (its middle u, its foot over the water, its letters' size on the bows and on the stern), the `scuppers`, `ports` and `anchor` along u, the
# `door` of the saloon (v), the front of the houses bowed out by `bow_front`, the funnel leaning aft by `lean`, the `vents` and `buoys` and `chest` of the open deck, its `awning` (from u to u, half as wide, over the
# deck, its rise in the middle), the `hatch`, `windlass`, `coils` (u, v, radius) and `freight` (u, v, half length, half width, height, turn) of the deck.
FERRY = dict(white=(0.98, 0.94, 0.85), cream=(0.93, 0.86, 0.72), accent=(0.15, 0.50, 0.53), boot=(0.50, 0.22, 0.17), teak=(0.66, 0.42, 0.24), rail=(0.42, 0.27, 0.17), varnish=(0.80, 0.54, 0.32), deck=(0.76, 0.63, 0.45),
             buoy=(0.70, 0.20, 0.16), crate=(0.72, 0.56, 0.36),
             tuck=0.42, round=0.55, counter=1.1, flare=0.62, rub=0.10, rub_high=0.17, planks=16, name=dict(text='カモメ丸', u=6.7, w=1.60, size=0.40, stern=0.34),
             scuppers=(-9.0, -5.0, -2.0, 1.0, 4.0), ports=(3.6, 4.8, 6.0), ports_at=0.72, anchor=(8.75, 2.10), door=0.95, bow_front=0.30, lean=0.45, vents=((-0.1, 1.05), (-0.1, -1.05)), buoys=(-7.6, -2.6), chest=-0.35,
             rail_high=1.0, awning=dict(u=(-8.7, -3.15), half=2.15, w=2.12, rise=0.26, stripes=11, posts=4), hatch=(5.9, 0.0), windlass=7.55, coils=((-10.1, 0.75, 0.26), (7.4, 0.95, 0.20)),
             freight=((-9.05, -1.02, 0.36, 0.28, 0.50, 0.05), (-8.3, -1.05, 0.27, 0.24, 0.36, 0.3)))

# how she is shaded (shade.py): an edge of more than `crease` degrees stays an edge; the lattices, how many and their `cell`, the rays, where each is asked (metres), what one that goes down counts, how dark the darkest corner is
SHADE = dict(crease=47.0, cell=0.07, lattices=4, rays=40, steps=(0.0, 0.08, 0.18, 0.32, 0.5, 0.75, 1.1, 1.6), off=0.13, down=0.35, strength=0.85)

# letters as strokes of a brush, each a line of points in a square (right, up)
STROKES = {'カ': (((.12, .70), (.86, .70), (.80, .12), (.66, .17)), ((.47, .95), (.45, .60), (.35, .30), (.12, .06))),
           'モ': (((.18, .87), (.82, .87)), ((.08, .53), (.92, .53)), ((.46, .87), (.46, .20), (.56, .10), (.88, .10))),
           'メ': (((.78, .93), (.62, .55), (.40, .26), (.10, .06)), ((.24, .68), (.55, .42), (.86, .13))),
           'ハ': (((.36, .78), (.28, .42), (.06, .08)), ((.62, .80), (.76, .46), (.94, .10))),
           'マ': (((.10, .82), (.90, .82), (.72, .54), (.46, .30)), ((.30, .46), (.48, .28), (.64, .08))),
           'ト': (((.36, .94), (.36, .04)), ((.36, .62), (.60, .48), (.80, .34))),
           'オ': (((.06, .66), (.94, .66)), ((.62, .94), (.62, .12), (.46, .16)), ((.60, .64), (.38, .36), (.08, .14))),
           'キ': (((.14, .70), (.84, .78)), ((.06, .38), (.94, .48)), ((.42, .96), (.52, .50), (.62, .04))),
           'イ': (((.84, .92), (.52, .62), (.08, .38)), ((.54, .60), (.54, .04))),
           'ソ': (((.12, .86), (.20, .70), (.26, .54)), ((.86, .88), (.76, .52), (.54, .22), (.26, .05))),
           'ツ': (((.08, .82), (.20, .56)), ((.38, .88), (.48, .62)), ((.90, .84), (.78, .46), (.54, .18), (.28, .05))),
           'バ': (((.32, .72), (.24, .38), (.04, .08)), ((.56, .74), (.72, .42), (.90, .10)), ((.70, .98), (.78, .84)), ((.88, .98), (.96, .84))),
           'ミ': (((.20, .90), (.50, .82), (.78, .70)), ((.22, .60), (.48, .53), (.74, .42)), ((.12, .28), (.50, .18), (.86, .04))),
           'サ': (((.05, .66), (.95, .66)), ((.30, .92), (.30, .34)), ((.70, .92), (.70, .44), (.58, .20), (.34, .04))),
           'シ': (((.18, .90), (.42, .78)), ((.10, .62), (.34, .50)), ((.14, .08), (.48, .20), (.74, .44), (.92, .74))),
           'ナ': (((.06, .62), (.94, .62)), ((.52, .94), (.50, .56), (.38, .26), (.14, .04))),
           '丸': (((.08, .66), (.70, .66), (.70, .20), (.76, .09), (.92, .09), (.95, .28)), ((.42, .95), (.40, .60), (.28, .28), (.06, .05)), ((.20, .47), (.50, .27)))}
