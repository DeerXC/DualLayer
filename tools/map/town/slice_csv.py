"""data/slice.csv: the table of finds for the C++ tests (tests/test_slice.cpp stands a body on each, tests/test_route.cpp floods to each).

One row each: F, id, kind, moments (1 A, 2 B, 3 both), x, up, z (the game's axes), the thing that has to be done first ('' for none), whether the body stands exactly there (a floor, not a
scene: a view, a mark, a way). The island's `y` is the game's `z` and its `z` is the game's up.
"""
from island.parts import q4

STANDS = ('view', 'clue', 'reward', 'mark', 'way')        # kinds that are a floor to stand on: the others are props that may stand on the spot
BITS = {'A': 1, 'B': 2}


def rows(fs):
    """`fs`: the table of finds as the island holds it (t['finds'], each at the height of its floor)."""
    out = []
    for f in fs:
        m = sum(BITS[c] for c in f.moments if c in BITS)
        out.append(('F', f.id, f.kind, m, round(f.xy[0], 3), round(f.z, 3), round(f.xy[1], 3), f.after, 1 if f.kind in STANDS and not f.after else 0))
    return out


def write(path, fs):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('# tools/map/town/slice_csv.py: kind,id,find-kind,moments,x,up,z,after,stands  (F: a find; L: a place where the lantern is set down to hold a floor of A in B)\n')
        for r in rows(fs):
            fh.write(','.join(str(c) for c in r) + '\n')
        x, y, z = q4.cellar_lantern_spot()
        fh.write('L,lantern at the cellar,lantern,1,%.3f,%.3f,%.3f,,0\n' % (x, z, y))
    return len(rows(fs))
