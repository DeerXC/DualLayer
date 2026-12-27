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
