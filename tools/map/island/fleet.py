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
_BASE = dict(hull=CREAM, boot=(0.42, 0.20, 0.16), rail=(0.50, 0.33, 0.21), stem=(0.46, 0.30, 0.19), inside=(0.58, 0.70, 0.68), boards=(0.54, 0.47, 0.39), deck=(0.68, 0.54, 0.38), bench=(0.62, 0.54, 0.42),
             spar=(0.74, 0.56, 0.36), sail=(0.86, 0.79, 0.66), net=(0.50, 0.31, 0.22), cork=(0.80, 0.58, 0.34), box=(0.56, 0.52, 0.44), crate=(0.72, 0.56, 0.36), bare=BARE, sails=True, yard=(0.0, 0.0), cargo='net', tyres=((-0.35, 1), (0.25, 1)))
# the loads: things and where they stand in the boat (u, v), then what the thing takes (parts/boats.py stow): a net's half length, half width and height, the turn of a crate, how many pots or floats, the radius of a tub or a coil,
# the side the oars lie on
CARGO = dict(net=(('engine', -0.56, 0.0), ('net', -1.50, 0.0, 0.46, 0.50, 0.30), ('fish', 0.32, 0.28, 0.12), ('crate', 0.32, -0.27, -0.2), ('oars', -1)),
             pots=(('engine', -1.30, 0.0), ('pots', -0.62, 0.16, 4), ('pots', 0.27, 0.0, 6), ('coil', -0.35, -0.36, 0.17), ('oars', 1)),
             lines=(('engine', -0.62, 0.0), ('tub', -1.32, 0.24, 0.24), ('tub', -1.72, -0.18, 0.22), ('fish', 0.30, -0.30, 1.5), ('floats', 0.42, 0.22, 6)))

# what each boat has of its own: by its number (harbour.BOAT_SPOTS, then spec.FAIR_BOATS)
LOOKS = [dict(_BASE, seed=k, **own) for k, own in enumerate((
    dict(sheer=RED, cargo='pots', yard=(0.0, -0.5), tyres=((-0.5, 1),)), dict(sheer=BLUE, cargo='lines', patch=(-1, 1, 3, 6)), dict(hull=TEAL, sheer=CREAM, net=(0.33, 0.46, 0.42)), dict(sheer=GREEN, cargo='pots', yard=(0.1, -0.35), tyres=((0.1, 1),), net=(0.33, 0.46, 0.42), inside=(0.76, 0.66, 0.48)), dict(sheer=OCHRE, cargo='lines', yard=(0.1, -0.7), tyres=((0.0, 1), (-0.6, -1))), dict(hull=(0.72, 0.36, 0.26), sheer=CREAM, sails=False),
    dict(sheer=BLUE), dict(sheer=TEAL, cargo='lines', yard=(-0.1, -0.2), tyres=((-0.1, 1), (-0.1, -1))), dict(hull=BLUE, sheer=CREAM, cargo='pots'), dict(sheer=RED), dict(sheer=TEAL, net=(0.33, 0.46, 0.42), sails=False, patch=(1, 1, 4, 7), tyres=((-0.35, -1), (0.25, -1))), dict(hull=(0.80, 0.60, 0.30), sheer=(0.52, 0.24, 0.17), cargo='pots', sails=False, tyres=((-0.35, -1), (0.25, -1)))))]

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
           '丸': (((.08, .66), (.70, .66), (.70, .20), (.76, .09), (.92, .09), (.95, .28)), ((.42, .95), (.40, .60), (.28, .28), (.06, .05)), ((.20, .47), (.50, .27)))}
