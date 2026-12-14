"""The numbers of the island that docs/DESIGN.md quotes (7.2, 7.3, 7.10, 7.11, 7.12): measured on the built island, with the tables of the ways and the loops as the design prints them."""
import collections
import math
import re

from . import checks, finds, net, sight

MOMENTS = {'AB': 'both', 'A': 'A', 'B': 'B'}


def short(name):
    """A name of a way as the loop table prints it: without its note in brackets and its article."""
    name = re.sub(r' \(.*\)', '', name)
    return name[4:] if name.startswith('the ') else name


def measure(t, blds):
    """The numbers, as a dict, and the two tables (the ways, the loops) as lists of markdown rows."""
    r = net.analyse(t)
    ways = t['ways']
    res, info = checks.run(t, blds)                      # (without the art's walls: only the numbers are read here)
    worst = max(sight.blind_stretches(t, blds).items(), key=lambda kv: kv[1])
    gaps = [abs(a['z'][i] - b['z'][j]) for a, b, i, j in checks.join_pairs(t, r['joins'])]
    kinds = collections.Counter(w['kind'] for w in ways)
    fs = finds.all_finds()
    n = dict(ways=len(ways), outside=sum(1 for w in ways if not w.get('plaza')), meters=int(round(sum(w['len'] for w in ways), -1)), kinds=dict(kinds),
             buildings=len(blds), houses=sum(1 for b in blds if b['kind'] == 'house'), places=r['nodes'], junctions=sum(1 for v in r['G'].nodes if r['G'].degree(v) >= 3),
             loops=r['loops_union'], loops_a=r['loops_A'], loops_b=r['loops_B'], loop_kinds=r['loop_kinds'], walk=round(r['walk_light']), routes=r['routes_to_light'],
             joins=len(gaps), gap=max(gaps), seen=int(info['coverage'].split('%')[0]), blind=int(worst[1]), blind_way=worst[0], checks=len(res),
             finds=len(fs), finds_by_kind=dict(collections.Counter(f.kind for f in fs)), reads=sum(1 for f in fs if f.read),
             finds_a=sum(1 for f in fs if f.moments == 'A'), finds_b=sum(1 for f in fs if f.moments == 'B'))
    rows = ['| Way | Kind | Length | Steepest | Moments |', '|---|---|---|---|---|']
    for w in ways:
        rows.append(f"| {w['name'] or w['id']} | {w['kind']} | {round(w['len'])} m | {round(math.degrees(math.atan(w['maxgrade'])))} degrees | {MOMENTS[w['open']]} |")
    names = {w['id']: (w['name'] or w['id']) for w in ways}
    loops = ['| Loop | Length | Walkable in | Layer in it |', '|---|---|---|---|']
    for length, k, ids, layer in sorted(r['loops_detail']):
        loops.append(f"| {', '.join(dict.fromkeys(short(names[i]) for i in ids))} | {length} m | {'either moment' if k == 'either' else k} | {'; '.join(dict.fromkeys(short(names[i]) for i in layer))} |")
    return n, rows, loops
