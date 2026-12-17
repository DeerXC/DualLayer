"""data/slice.csv: the table of finds for the C++ tests (tests/test_slice.cpp stands a body on each, tests/test_route.cpp floods to each).

One row for each find of the island that is built (a find whose moments hold A): F, id, kind, prop states (a mask, tools/map/dlt.py: INTACT for A, ALL_STATES for both), x, up, z (the game's axes), the thing that has to be done first ('' for none), whether the body stands exactly there (a floor, not a
scene: a view, a mark, a way). The island's `y` is the game's `z` and its `z` is the game's up.
"""
import dlt

STANDS = ('view', 'clue', 'reward', 'mark', 'way')        # kinds that are a floor to stand on: the others are props that may stand on the spot


def rows(fs):
    """`fs`: the table of finds as the island holds it (t['finds'], each at the height of its floor)."""
    out = []
    for f in fs:
        if 'A' not in f.moments:
            continue
        m = dlt.ALL_STATES if 'B' in f.moments else dlt.INTACT     # its moments (it holds A) as prop states
        out.append(('F', f.id, f.kind, m, round(f.xy[0], 3), round(f.z, 3), round(f.xy[1], 3), f.after, 1 if f.kind in STANDS and not f.after else 0))
    return out


def write(path, fs):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('# tools/map/town/slice_csv.py: kind,id,find-kind,states,x,up,z,after,stands  (F: a find)\n')
        for r in rows(fs):
            fh.write(','.join(str(c) for c in r) + '\n')
    return len(rows(fs))
