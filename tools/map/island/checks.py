"""The paper gate (docs/DESIGN.md 7.10) on the built island: the net as a graph in two moments, the grades, the joins, the sight lines.

Each check is (name, ok, detail). KNOWN_OPEN names the checks that DESIGN 14 lists as not yet met: they are reported and do not fail the gate.
"""
import math
import numpy as np

from shapely.geometry import LineString

from . import afloat, finds, lots, net, sight, spec, terrain as T, ways as Wy, world
from .parts import houses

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
    float_ = []                                                          # a way over ground that it may not change must be at its height: otherwise the way floats or the body steps off a wall
    for w in t['ways']:
        if w.get('underground') or w.get('flat') is not None or w.get('nocarve'):
            continue
        for p_, z_ in zip(w['p'], w['z']):
            iy_, ix_ = T.cell(p_[0], p_[1])
            if t['protect'][iy_, ix_] and abs(z_ - float(t['Hc'][iy_, ix_])) > 0.3:
                float_.append(w['id']); break
    add('no way floats over ground that it may not change (a quay, a square)', not float_, ', '.join(float_))
    crossed = Wy.crossings(t['ways'])
    add('no two ways cross without a join', not crossed, ', '.join('%s x %s' % c for c in crossed))
    through = [(w['id'], k) for w in t['ways'] if not w.get('underground') for k, shape in Wy.keep_out().items()
               if w['id'] not in Wy.KEEP_OUT_BUT[k] and LineString(w['p']).intersects(shape)]
    add('no way runs through the hall, the crag, the church or the cottage', not through, str(through))
    from .parts import underground
    add('the ground lies over the tunnel under the headland, 0.3 m or more over its ceiling', underground.clearance(t) >= 0.3, '%.2f m' % underground.clearance(t))
    sh_ = world.shared(t, blds)                                          # the props stand on what is built: a prop with no floor under it (in the air, in the sea, in a rock) is not made
    afloat_ = []                                                         # nothing drawn hangs in the air (afloat.py)
    for m_ in 'AB':
        for x_, y_, z_, n_ in afloat.floating(world.objects(t, blds, m_, sh_), t['Hc'], (T.X0, T.Y0, T.X1, T.Y1)):
            afloat_.append('%s: %d triangles at %.1f,%.1f,%.1f' % (m_, n_, x_, y_, z_))
    homeless = sorted(set(sh_.homeless['A']) | set(sh_.homeless['B']))
    add('every prop of the table of finds has a floor under it (none in the air or in the ground)', not homeless, ', '.join(homeless))
    add('every drawn piece touches something (nothing hangs in the air)', not afloat_, '; '.join(afloat_))
    placed = t['finds']                                                      # (the table as it is built: what stands on a way was moved off it)
    onway = []
    for f in placed:
        if f.prop not in finds.SOLID_PROPS or f.args.get('against_wall'):
            continue
        for w in t['ways']:
            if w.get('underground') or w.get('plaza') or (w.get('flat') is not None and w['kind'] != 'street'):
                continue
            d_ = np.hypot(*(w['p'] - np.array(f.xy)).T)
            i_ = int(d_.argmin())
            if abs(float(w['z'][i_]) - f.z) <= 1.0 and d_[i_] < w['w'] / 2 + 0.3:
                onway.append(f.id + ' on ' + w['id'])
    add('no solid prop stands on a way (a bench on a stair closes it)', not onway, ', '.join(onway))
    hang = []                                                            # a wall must meet the ground on every side: no house hangs over a drop (docs/DESIGN.md 3.4)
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
