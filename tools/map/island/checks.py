"""The paper gate (docs/DESIGN.md 7.10) on the built island: the net as a graph, the grades, the joins, the sight lines.

Each check is (name, ok, detail). KNOWN_OPEN names the checks known not to be met yet, each with the detail it is known to fail with and
the reason: such a failure is reported and does not fail the gate; a failure with any other detail does.
"""
import math
import numpy as np

from shapely.geometry import LineString

import dlt

from . import finds, lots, net, sight, spec, terrain as T, ways as Wy, world
from .parts import houses

KNOWN_OPEN = {'every dead end gives something': ('cliffstair_w, upperarch_n', "cliffstair_w ends at the foot of the cliff and upperarch_n at a closed way (ways.py): neither has a thing to find yet"),
              'two ways from the quay to the lighthouse share no stretch': ('1 routes, shortest 115 m', 'the second route runs over closed ways (ways.py)'),
              'the aerial thread (8.8) has two or more clues in more than one district': ('0 clues', 'its clues are talk, photos and things read (data/clues.tsv, DESIGN 8.8): this check counts the finds alone'),
              'the sea watch thread (8.9) has two or more clues in more than one district': ('0 clues', 'its clues are talk, photos and things read (data/clues.tsv, DESIGN 8.9): this check counts the finds alone'),
              'the stair thread (8.10) has two or more clues in more than one district': ('3 clues in market', 'every clue of DESIGN 8.10 stands round the stall stair, in the market: a clue in a second district is the author\'s call'),
              'the family thread (8.11) has two or more clues in more than one district': ('1 clues in summit', 'the others are the two at home (parts/home.py), the backs of photos, Teru\'s words and E4: none is a row of the finds')}
MOMENTS = (('at noon', dlt.NOON), ('in the evening', dlt.EVENING), ('in the night', dlt.STORM))     # the three moments that are played (DESIGN 3.12), as prop states
EXCEPTED = {dlt.STORM: ('stallstair',)}       # the stall stair, down in the night until the stair thread is done (DESIGN 7.3): no place is reached only by it


def known_open(known, name, detail):
    """True when a failed check fails exactly as the table `known` (a KNOWN_OPEN) expects: a new dead end, a changed route or a farther floor is a
    failure again. The plan's checks use it too."""
    return name in known and known[name][0] == detail


def reach_by_moment(t):
    """(name, ok, detail) for each moment that is played: every way is reached from the quay over the ways open in it, the ways EXCEPTED in it aside (DESIGN 7.10)."""
    res = []
    for name, state in MOMENTS:
        cut = [w for w in net.unreached(t, state) if w not in EXCEPTED.get(state, ())]
        res.append((f'every way is reached from the quay {name}', not cut, ', '.join(cut)))
    return res


def clues_by_thread(clues):
    """(name, ok, detail) for each thread of DESIGN 8.8 to 8.11: it has two or more clues, in more than one district (7.10). `clues`: (id, thread, district) rows
    (finds.clues)."""
    res = []
    for thread, section in finds.THREADS.items():
        where = [d for _, th, d in clues if th == thread]
        ds = sorted(set(where))
        res.append((f'the {thread} thread ({section}) has two or more clues in more than one district', len(where) >= 2 and len(ds) >= 2,
                    f'{len(where)} clues' + (' in ' + ', '.join(ds) if ds else '')))
    return res


def join_pairs(t, J):
    """(way a, way b, index, index) for every declared join, to measure the step in height."""
    by = {w['id']: w for w in t['ways']}
    groups = {}
    for wid, idxs in J.joined.items():
        for i in idxs:
            groups.setdefault(J.find((wid, i)), []).append((wid, i))
    return [(by[a], by[b], i, j) for members in groups.values() for (a, i), (b, j) in zip(members[:-1], members[1:])]


def run(t, blds, art=None):
    """(results, info): the checks and what was measured. `art`: the triangles the art draws, the walls a prop hangs on beside the generator's own
    (world.objects); without it a prop of an art wall counts as without one."""
    r = net.analyse(t)
    s = sight.run(t, blds)
    res = []

    def add(name, ok, detail=''):
        res.append((name, bool(ok), detail))
    res += reach_by_moment(t)
    add('every join is declared, close in plan and within a step in height', not r['issues'], '; '.join(r['issues']))
    over = [w['id'] for w in t['ways'] if math.degrees(math.atan(w['maxgrade'])) > spec.GRADE_DEG[w['kind']] + 0.5]
    add('every way is within its grade', not over, ', '.join(over))
    float_ = []                                                          # a way over ground that it may not change must be at its height: otherwise the way floats or the body steps off a wall
    for w in t['ways']:
        if w.get('flat') is not None or w.get('nocarve'):
            continue
        for p_, z_ in zip(w['p'], w['z']):
            iy_, ix_ = T.cell(p_[0], p_[1])
            if t['protect'][iy_, ix_] and abs(z_ - float(t['Hc'][iy_, ix_])) > 0.3:
                float_.append(w['id']); break
    add('no way floats over ground that it may not change (a quay, a square)', not float_, ', '.join(float_))
    crossed = Wy.crossings(t['ways'])
    add('no two ways cross without a join', not crossed, ', '.join('%s x %s' % c for c in crossed))
    through = [(w['id'], k) for w in t['ways'] for k, shape in Wy.keep_out().items()
               if w['id'] not in Wy.KEEP_OUT_BUT[k] and LineString(w['p']).intersects(shape)]
    add('no way runs through the hall, the crag, the church or the cottage', not through, str(through))
    sh_ = world.shared(t, blds)                                          # the props stand on what is built: a prop with no floor under it (in the air, in the sea, in a rock) is not made
    world.objects(t, blds, sh_, art=art)
    homeless = sorted(set(sh_.homeless))
    add('every prop of the table of finds has a floor under it and a wall or a post to hang on (none in the air or in the ground)', not homeless, ', '.join(homeless))
    placed = t['finds']                                                      # (the table as it is built: what stands on a way was moved off it)
    onway = []
    for f in placed:
        if f.prop not in finds.SOLID_PROPS or f.args.get('against_wall') or f.on.startswith('way:'):        # (put there by name: finds.beside_ways)
            continue
        for w in t['ways']:
            if w.get('plaza') or (w.get('flat') is not None and w['kind'] != 'street'):
                continue
            d_ = np.hypot(*(w['p'] - np.array(f.xy)).T)
            i_ = int(d_.argmin())
            if abs(float(w['z'][i_]) - f.z) <= 1.0 and d_[i_] < w['w'] / 2 + 0.3:
                onway.append(f.id + ' on ' + w['id'])
    add('no solid prop stands on a way (a bench on a stair closes it)', not onway, ', '.join(onway))
    loose = []                                                           # a prop that was moved off its way kept the height of the way and hung over the ground (the keeper's bench, 1.3 m)
    for f in placed:
        if f.prop == 'bench' and not f.on and not f.over and finds.floor_under(t, blds, *f.xy)[1] == 'ground':
            a_ = f.args.get('facing', 0.0); u_ = np.array([math.cos(a_), math.sin(a_)]); n_ = np.array([-u_[1], u_[0]])
            legs = [np.array(f.xy) + sx * 0.75 * u_ + sy * 0.2 * n_ for sx in (-1, 1) for sy in (-1, 1)]
            gap = max(abs(T.height_at(t['Hc'], *q) - f.z) for q in legs)
            if gap > 0.15:
                loose.append('%s by %.2f m' % (f.id, gap))
    add('every bench on the ground stands on it with all its legs', not loose, ', '.join(loose))
    hang = []                                                            # a wall must meet the ground on every side: no house hangs over a drop (docs/DESIGN.md 7.10)
    for b_ in blds:
        if b_['kind'] in ('tower', 'hall', 'church', 'office', 'hut', 'cottage'):
            continue
        cs_ = houses.corners(b_)
        zb_ = houses.wall_foot(t['Hc'], b_, t.get('hole'))
        for i_ in range(4):
            a_ = np.array(cs_[i_]); c_ = np.array(cs_[(i_ + 1) % 4]); L_ = np.linalg.norm(c_ - a_)
            if L_ < 1e-6:
                continue
            u_ = (c_ - a_) / L_; n_ = np.array([u_[1], -u_[0]])
            if ((a_ + c_) / 2 - np.array(b_['c'])) @ n_ < 0:
                n_ = -n_
            for s_ in np.arange(0.1, L_, 0.5):
                q_ = a_ + u_ * s_ + n_ * 0.35
                iy_, ix_ = T.cell(q_[0], q_[1])
                if 0 <= ix_ < T.NX and 0 <= iy_ < T.NY and t['land'][iy_, ix_] and zb_ - float(t['Hc'][iy_, ix_]) > 0.1:
                    hang.append('%s at %.0f,%.0f' % (b_['kind'], b_['c'][0], b_['c'][1])); break
            else:
                continue
            break
    add('every wall meets the ground on all its sides (no house hangs over a drop)', not hang, ', '.join(hang))
    plinth_gap = []                                                      # the plinth of a house of the plan meets the ground all round it (houses.plinth_line, DESIGN 7.13):
    for b_ in blds:                                                      # its face goes under the ground and its top stands over it, everywhere along it
        if not b_.get('plinth'):
            continue
        zbot_ = houses.wall_foot(t['Hc'], b_, t.get('hole'))
        for (w0_, f0_, w1_, f1_, g0_, g1_, t0_, t1_, _d) in houses.plinth_line(t['Hc'], b_, zbot_):
            for s_ in np.linspace(0.0, 1.0, 6):
                q_ = f0_ + (f1_ - f0_) * s_
                iy_, ix_ = T.cell(q_[0], q_[1])
                if not (0 <= ix_ < T.NX and 0 <= iy_ < T.NY and t['land'][iy_, ix_]) or t['hole'][iy_, ix_]:
                    continue
                g_ = float(T.height_at(t['Hc'], q_[0], q_[1]))
                if g_ - zbot_ < 0.1 or t0_ + (t1_ - t0_) * s_ - g_ < 0.3:
                    plinth_gap.append('%s at %.0f,%.0f' % (b_['kind'], b_['c'][0], b_['c'][1])); break
            else:
                continue
            break
    add('every plinth meets the ground all round its house (its face goes under the ground, its top stands over it)', not plinth_gap, ', '.join(plinth_gap))
    on_way = [b['row'] for b in blds if b['row'] not in ('quay', 'gate', 'market', 'church', 'summit') and lots.on_a_way(b, t['ways'])]
    add('no house stands on a way', not on_way, ', '.join(on_way))
    gaps = [abs(a['z'][i] - b['z'][j]) for a, b, i, j in join_pairs(t, r['joins'])]
    add('the largest gap in height at a join', max(gaps, default=0) <= spec.JOIN_STEP_M, f'{max(gaps, default=0):.2f} m over {len(gaps)} joins')
    res += clues_by_thread(finds.clues(t['finds']))
    add('every dead end gives something', all(w in spec.REWARD for _, w in r['dead']), ', '.join(sorted({w for _, w in r['dead'] if w not in spec.REWARD})))
    add('two ways from the quay to the lighthouse share no stretch', r['routes_to_light'] >= 2, f"{r['routes_to_light']} routes, shortest {r['walk_light']:.0f} m")
    first = s['first']
    need = ['lighthouse', 'bell tower', 'harbour']
    add('the first frame sees the lighthouse, the tower and the harbour', all(first[k] for k in need), str({k: first[k] for k in need}))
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
        tag = 'pass' if ok else 'open' if known_open(KNOWN_OPEN, name, detail) else 'FAIL'
        bad += tag == 'FAIL'
        lines.append(f'  {tag:4s}  {name}' + (f'  ({detail})' if detail else '') + (f'  [{KNOWN_OPEN[name][1]}]' if tag == 'open' else ''))
    return lines, bad
