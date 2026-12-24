"""data/slice.csv: the table of finds for the C++ tests (tests/test_slice.cpp stands a body on each, tests/test_route.cpp floods to each).

One row for each find of the island: F, id, kind, prop states (a mask, tools/map/dlt.py: INTACT for the town before the storm (noon, evening, festival), STORM for the
night, ALL_STATES for every state), x, up, z
(the game's axes), the thing that has to be done first ('' for none), whether the body stands exactly there (a floor, not a scene: a view, a mark, a way), the thread of
its question (finds.THREAD: '' for none). A person or a prop of a thread carries it as a clue does; finds.clues counts only the clue, reward and mark
rows for 7.10's rule of two districts. The island's `y` is the game's `z` and its `z` is the game's up.
"""
from island import finds

from . import states_of

STANDS = ('view', 'clue', 'reward', 'mark', 'way')        # kinds that are a floor to stand on: the others are props that may stand on the spot


def rows(fs):
    """`fs`: the table of finds as the island holds it (t['finds'], each at the height of its floor)."""
    return [('F', f.id, f.kind, states_of(finds.moments_of(f)), round(f.xy[0], 3), round(f.z, 3), round(f.xy[1], 3), f.after, 1 if f.kind in STANDS and not f.after else 0,
             finds.THREAD.get(f.question, '')) for f in fs]


def write(path, fs):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('# tools/map/town/slice_csv.py: kind,id,find-kind,states,x,up,z,after,stands,thread  (F: a find)\n')
        for r in rows(fs):
            fh.write(','.join(str(c) for c in r) + '\n')
    return len(rows(fs))
