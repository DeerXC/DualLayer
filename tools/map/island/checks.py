"""The paper gate (docs/DESIGN.md 0, 7.10) on the built island: the net as a graph in two moments, the grades, the joins, the sight lines.

Each check is (name, ok, detail). KNOWN_OPEN names the checks that DESIGN 14 lists as not yet met: they are reported and do not fail the gate.
"""
import math

from shapely.geometry import LineString

from . import lots, net, sight, spec, ways as Wy

KNOWN_OPEN = {}


def join_pairs(t, J):
    """(way a, way b, index, index) for every declared join, to measure the step in height."""
    by = {w['id']: w for w in t['ways']}
    groups = {}
    for wid, idxs in J.joined.items():
        for i in idxs:
            groups.setdefault(J.find((wid, i)), []).append((wid, i))
    return [(by[a], by[b], i, j) for members in groups.values() for (a, i), (b, j) in zip(members[:-1], members[1:])]


def run(t, blds):
    """(results, info): the checks and what was measured."""
    r = net.analyse(t)
    s = sight.run(t, blds)
    res = []

    def add(name, ok, detail=''):
        res.append((name, bool(ok), detail))
    add('every way is reached from the quay', not r['unreached_ways'], ', '.join(r['unreached_ways']))
    add('every join is declared, close in plan and within a step in height', not r['issues'], '; '.join(r['issues']))
    over = [w['id'] for w in t['ways'] if math.degrees(math.atan(w['maxgrade'])) > spec.GRADE_DEG[w['kind']] + 0.5]
    add('every way is within its grade', not over, ', '.join(over))
    crossed = Wy.crossings(t['ways'])
    add('no two ways cross without a join', not crossed, ', '.join('%s x %s' % c for c in crossed))
    through = [(w['id'], k) for w in t['ways'] if not w.get('underground') for k, shape in Wy.keep_out().items()
               if w['id'] not in Wy.KEEP_OUT_BUT[k] and LineString(w['p']).intersects(shape)]
    add('no way runs through the hall, the crag, the church or the cottage', not through, str(through))
    from .parts import underground
    add('the ground lies over the tunnel under the headland, 0.3 m or more over its ceiling', underground.clearance(t) >= 0.3, '%.2f m' % underground.clearance(t))
    on_way = [b['row'] for b in blds if b['row'] not in ('quay', 'gate', 'market', 'church', 'summit') and lots.on_a_way(b, t['ways'])]
    add('no house stands on a way', not on_way, ', '.join(on_way))
    gaps = [abs(a['z'][i] - b['z'][j]) for a, b, i, j in join_pairs(t, r['joins'])]
    add('the largest gap in height at a join', max(gaps, default=0) <= spec.JOIN_STEP_M, f'{max(gaps, default=0):.2f} m over {len(gaps)} joins')
    add('every dead end gives something', all(w in spec.REWARD for _, w in r['dead']), ', '.join(sorted({w for _, w in r['dead'] if w not in spec.REWARD})))
    nolayer = [(L, k) for (L, k, _ways, layer) in r['loops_detail'] if not layer]
    add('every loop carries something of the layers', not nolayer, f"{len(r['loops_detail'])} loops; without: {nolayer}")
    add('two ways from the quay to the lighthouse share no stretch', r['routes_to_light'] >= 2, f"{r['routes_to_light']} routes, shortest {r['walk_light']:.0f} m with {r['walk_light_switches']} switches")
    add('a loop needs a switch in the middle', r['loop_kinds']['needs a switch'] >= 1, str(r['loop_kinds']))
    first = s['first']
    need = ['lighthouse', 'bell tower', 'heap (B)', 'wreck mast (B)', 'harbour']
    add('the first frame sees the lighthouse, the tower, the heap, the mast and the harbour', all(first[k] for k in need), str({k: first[k] for k in need}))
    for id_, o in sorted(t['overlooks'].items()):
        miss = [m for m in o['must'] if not s['overlooks'][id_][1].get(m)]
        add(f'overlook {id_} sees what the plan lists', not miss, f'misses {miss}' if miss else o['text'])
    worst = max(sight.blind_stretches(t, blds).items(), key=lambda kv: kv[1])
    add('no street is longer than 25 m without a tower in view', worst[1] <= 25, f'longest {worst[1]:.0f} m ({worst[0]})')
    seen, tot = s['coverage']
    return res, dict(net=r, sight=s, coverage=f'{100 * seen / tot:.0f}% of {tot} sampled points of the net see a tower')


def report(results):
    """(lines for the console, number of failures that are not known open)."""
    lines = []; bad = 0
    for name, ok, detail in results:
        tag = 'pass' if ok else 'open' if name in KNOWN_OPEN else 'FAIL'
        bad += tag == 'FAIL'
        lines.append(f'  {tag:4s}  {name}' + (f'  ({detail})' if detail else '') + (f'  [{KNOWN_OPEN[name]}]' if tag == 'open' else ''))
    return lines, bad
