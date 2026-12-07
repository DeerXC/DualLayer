"""The paper gate on a plan of platforms (docs/DESIGN.md 7.10 and the measures of the proposal of map v5).

    contacts(plan)     the joins that the outlines make, classified by the heights of 7.4
    ways_graph(plan)   every way between platforms: (a, b, kind, moments, after), the drops one way only
    reach(plan)        a search over (platform, moment, acts done) from the start: what is reached, and with which acts
    run(plan)          the checks, as (name, ok, detail), and the measures
"""
import itertools
from collections import defaultdict, deque

import networkx as nx
import numpy as np
from shapely.geometry import Point

from .model import BAND, CLIMB, CONTACT, GRADE_DEG, GRIP, STEP, TOUCH

SAMPLE = 0.25          # metres between two samples along a contact


def shared_moments(a, b):
    return ''.join(m for m in 'AB' if (m in a.moments or (m == 'B' and a.held)) and (m in b.moments or (m == 'B' and b.held)))


def stacked(a, b):
    """Two floors one over the other (their outlines overlap): no contact between them."""
    return a.poly.intersection(b.poly).area > 0.05


def outline_points(poly):
    """Points every SAMPLE metres round the outline of a polygon (of each part, and of its holes)."""
    pts = []
    for line in getattr(poly.boundary, 'geoms', [poly.boundary]):
        n = max(2, int(line.length / SAMPLE))
        pts += [line.interpolate(i / n, normalized=True) for i in range(n)]
    return pts


def contact_heights(a, b):
    """(point, height of a there, height of b at the nearest point of its outline) along the stretch where the outlines of a and b are within TOUCH."""
    out = []
    for p in outline_points(a.poly):
        if b.poly.distance(p) < TOUCH:
            q = b.poly.boundary.interpolate(b.poly.boundary.project(p))
            out.append(((p.x, p.y), a.z_at(p.x, p.y), b.z_at(q.x, q.y)))
    return out


def classify(dz):
    """What a difference in height says (7.4), seen from the lower side going up."""
    dz = abs(dz)
    return 'step' if dz <= STEP else 'climb' if dz <= CLIMB else 'band' if dz < BAND else 'wall'


def contacts(plan):
    """The joins the outlines make: [(a, b, kind, point, moments)], kind step or climb (both ways) or drop (from the higher, one way); and the faults [(text)]."""
    P = plan.platforms
    declared = {frozenset((e.a, e.b)) for e in plan.edges}
    out, faults = [], []
    for a, b in itertools.combinations(P, 2):
        mm = shared_moments(a, b)
        if not mm or not a.contact or not b.contact or frozenset((a.id, b.id)) in declared or a.poly.distance(b.poly) >= TOUCH or stacked(a, b):
            continue
        cs = contact_heights(a, b)
        if len(cs) * SAMPLE < CONTACT:
            continue
        kinds = defaultdict(list)
        for pt, za, zb in cs:
            kinds[classify(za - zb)].append((pt, za, zb))
        best = None
        for k in ('step', 'climb'):
            if len(kinds[k]) * SAMPLE >= CONTACT:
                best = k; break
        if kinds['band']:
            pt, za, zb = kinds['band'][len(kinds['band']) // 2]
            faults.append(f"{a.id} and {b.id} touch with a top {abs(za - zb):.2f} m high at ({pt[0]:.1f}, {pt[1]:.1f}): 2.0 to 2.6 m says nothing (7.4)")
        if best:
            pt, za, zb = kinds[best][len(kinds[best]) // 2]
            out.append((a.id, b.id, best, pt, mm))
        elif kinds['wall']:
            pt, za, zb = kinds['wall'][len(kinds['wall']) // 2]
            hi, lo = (a.id, b.id) if za > zb else (b.id, a.id)
            out.append((hi, lo, 'drop', pt, mm))
    return out, faults


def check_edge(plan, e):
    """A fault of a declared edge, or ''. Its kind must agree with the heights of its two platforms at its point."""
    by = plan.by_id()
    if e.a not in by or e.b not in by:
        return f"edge {e.a}-{e.b}: no such platform"
    a, b = by[e.a], by[e.b]
    dz = a.z_at(*e.at) - b.z_at(*e.at)
    if e.kind in ('step', 'door') and abs(dz) > STEP + 1e-6:
        return f"{e.kind} {e.a}-{e.b} at {e.at}: {abs(dz):.2f} m is not a step"
    if e.kind == 'climb' and not (STEP < abs(dz) <= CLIMB + 1e-6):
        return f"climb {e.a}-{e.b} at {e.at}: {abs(dz):.2f} m is not a ledge (0.45 to 2.0)"
    if e.kind == 'grip' and not (CLIMB < abs(dz) <= GRIP + 1e-6):
        return f"grip {e.a}-{e.b} at {e.at}: {abs(dz):.2f} m is not a grip (2.0 to 3.0)"
    if e.kind == 'drop' and dz <= STEP:
        return f"drop {e.a}-{e.b} at {e.at}: {e.a} is not higher by more than a step"
    if e.kind == 'wall' and abs(dz) <= BAND and not e.name.startswith(('parapet', 'wall of')):
        return f"wall {e.a}-{e.b} at {e.at}: {abs(dz):.2f} m does not close a way (over 2.6 m, a parapet, or the wall of a building)"
    return ''


def ways_graph(plan):
    """Every way between platforms: (a, b, kind, moments, after) for each direction it can be walked."""
    walls = {frozenset((e.a, e.b)) for e in plan.edges if e.kind == 'wall'}
    out = []
    cs, _ = contacts(plan)
    for a, b, kind, _pt, mm in cs:
        if frozenset((a, b)) in walls:
            continue
        out.append((a, b, kind, mm, ''))
        if kind != 'drop':
            out.append((b, a, kind, mm, ''))
    for e in plan.edges:
        if e.kind == 'wall':
            continue
        out.append((e.a, e.b, e.kind, e.moments, e.after))
        if e.kind != 'drop':
            out.append((e.b, e.a, e.kind, e.moments, e.after))
    return out


def reach(plan, acts_allowed=None, lantern=True, switch=True):
    """From the start: {(platform, moment)} reached and the acts done, for the given set of acts the player may do (None: all of them)."""
    by = plan.by_id()
    ways = defaultdict(list)
    for a, b, kind, mm, after in ways_graph(plan):
        ways[a].append((b, kind, mm, after))
    allowed = {a.id for a in plan.acts} if acts_allowed is None else set(acts_allowed)
    flags = frozenset()
    seen_all = set()
    while True:
        seen = set()
        q = deque([plan.start])
        seen.add(plan.start)
        while q:
            pid, m = q.popleft()
            p = by[pid]
            other = 'B' if m == 'A' else 'A'
            if switch and p.exists(other, flags) and (pid, other) not in seen:          # the switch: the same floor in the other moment
                seen.add((pid, other)); q.append((pid, other))
            for b, kind, mm, after in ways[pid]:
                if m not in mm and not (m == 'B' and by[b].held and by[b].held in flags):
                    continue
                if after and after not in flags:
                    continue
                if not by[b].exists(m, flags) or (b, m) in seen:
                    continue
                seen.add((b, m)); q.append((b, m))
        new = set(flags)
        for act in plan.acts:
            if act.id in allowed and act.id not in new and (act.where, 'A') in seen and all(n in new for n in act.needs):
                new.add(act.id)
        if lantern:
            for p in plan.platforms:
                if p.held and (p.id, 'A') in seen:
                    new.add(p.held)
        seen_all = seen
        if frozenset(new) == flags:
            return seen_all, flags
        flags = frozenset(new)


def union_graph(plan, flags):
    """The net as an undirected graph of platforms with every way that exists in some moment, labelled with its moments."""
    G = nx.Graph()
    by = plan.by_id()
    for p in plan.platforms:
        G.add_node(p.id)
    for a, b, kind, mm, after in ways_graph(plan):
        if after and after not in flags:
            continue
        ms = ''.join(m for m in mm if by[a].exists(m, flags) and by[b].exists(m, flags)) or mm
        if G.has_edge(a, b):
            G[a][b]['mm'] = ''.join(sorted(set(G[a][b]['mm'] + ms)))
            G[a][b]['kinds'].add(kind)
        else:
            G.add_edge(a, b, mm=ms, kinds={kind})
    return G


def run(plan, coverage_radius=12.0):
    """The checks: [(name, ok, detail)] and the measures {name: value}."""
    by = plan.by_id()
    res, info = [], {}

    def add(name, ok, detail=''):
        res.append((name, bool(ok), detail))
    ids = [p.id for p in plan.platforms]
    add('every platform has its own name', len(ids) == len(set(ids)), ', '.join(sorted({i for i in ids if ids.count(i) > 1})))
    bad = [p.id for p in plan.platforms if not p.poly.is_valid or p.poly.area < 0.5]
    add('every platform is a valid outline', not bad, ', '.join(bad))
    lost = [f.id for f in plan.points if not f.platform]
    add('every thing to find is on a floor of the plan', not lost, ', '.join(lost))
    steep = [f"{p.id} {p.grade_deg():.0f}" for p in plan.platforms if p.grade_deg() > GRADE_DEG.get(p.kind, 32) + 0.5]
    add('every slope is within its grade (11)', not steep, ', '.join(steep))
    efaults = [f for f in (check_edge(plan, e) for e in plan.edges) if f]
    add('every declared edge agrees with the heights (7.4)', not efaults, '; '.join(efaults))
    cs, cfaults = contacts(plan)
    add('no top between 2.0 and 2.6 m where floors touch (7.4)', not cfaults, '; '.join(cfaults))
    same = []
    for a, b in itertools.combinations(plan.platforms, 2):
        if shared_moments(a, b) and stacked(a, b):
            za, zb = a.z_range(), b.z_range()
            if za[0] - 0.45 < zb[1] and zb[0] - 0.45 < za[1] and a.level and b.level:
                same.append(f"{a.id}/{b.id}")
    add('no two floors of one moment overlap at one height', not same, ', '.join(same))
    seen0, _ = reach(plan, acts_allowed=[a.id for a in plan.acts if not a.answers])
    seen, flags = reach(plan)
    unreached = [p.id for p in plan.platforms if not any((p.id, m) in seen0 for m in 'AB')
                 and not (p.after and any(a.id == p.after and a.answers for a in plan.acts))]
    add('every platform is reached from the start with no question answered (3.4)', not unreached, ', '.join(unreached))
    late = [p.id for p in plan.platforms if p.after and not any((p.id, m) in seen for m in 'AB')]
    add('every platform that an act makes is reached after it', not late, ', '.join(late))
    blocked = [a.id for a in plan.acts if (a.where, 'A') not in seen0]
    add('every act can be done with no question answered (3.4)', not blocked, ', '.join(blocked))
    done = sorted(flags)
    add('every act is done by some order of play', all(a.id in flags for a in plan.acts), 'done: ' + ', '.join(done))
    G = union_graph(plan, flags)
    deg = dict(G.degree())
    found = defaultdict(list)
    for f in plan.points:
        if f.platform:
            found[f.platform].append(f)
    dead = [pid for pid, d in deg.items() if d <= 1 and not by[pid].exit and not any(f.kind != 'landmark' for f in found[pid])]
    add('every dead end gives something (7.7)', not dead, ', '.join(dead))
    loops = G.number_of_edges() - G.number_of_nodes() + nx.number_connected_components(G)
    basis = nx.minimum_cycle_basis(G)
    plain = []
    for cyc in basis:
        es = [G[cyc[i]][cyc[(i + 1) % len(cyc)]] for i in range(len(cyc))]
        if all(e['mm'] == 'AB' for e in es) and all(by[n].moments == 'AB' and not by[n].after for n in cyc) \
                and not any(f.moments != 'AB' for n in cyc for f in found[n]):
            plain.append('-'.join(cyc))
    add('every loop carries something of the two moments (7.10)', not plain, '; '.join(plain))
    info['loops'] = loops
    kinds = defaultdict(int)
    for cyc in basis:
        es = [G[cyc[i]][cyc[(i + 1) % len(cyc)]] for i in range(len(cyc))]
        inA = all('A' in e['mm'] for e in es); inB = all('B' in e['mm'] for e in es)
        kinds['either moment' if inA and inB else 'A only' if inA else 'B only' if inB else 'needs a switch'] += 1
    info['loops by moment'] = dict(kinds)
    stay, _ = reach(plan, acts_allowed=(), lantern=False, switch=False)
    info['floors reached in B without a switch'] = f"{len({p for p, m in stay})} of {len(plan.platforms)}"
    for d in sorted({p.district for p in plan.platforms}):
        ps = [p for p in plan.platforms if p.district == d]
        lv = sorted({round(z, 1) for p in ps for z in p.z_range()})
        tiers = [lv[0]] if lv else []
        for z in lv[1:]:
            if z - tiers[-1] >= 1.5:
                tiers.append(z)
        one = [p.id for p in ps if p.moments != 'AB' or p.after or p.held] + \
              [f"{e.a}-{e.b}" for e in plan.edges if e.kind != 'wall' and (e.moments != 'AB' or e.after) and by[e.a].district == d]
        add(f'{d}: three levels or more', len(tiers) >= 3, f"{len(tiers)} levels: " + ', '.join(f'{z:g}' for z in tiers))
        add(f'{d}: two ways of one moment or more', len(one) >= 2, f"{len(one)}: " + ', '.join(one))
        pts = [f for f in plan.points if f.platform and by[f.platform].district == d]
        area = sum(p.poly.area for p in ps)
        info[f'{d}: area of floor (m2)'] = round(area)
        info[f'{d}: things to find'] = len(pts)
        info[f'{d}: things per 100 m2'] = round(100 * len(pts) / max(area, 1), 2)
        far = farthest_from_finds(ps, pts, coverage_radius)
        add(f'{d}: no floor farther than {coverage_radius:g} m from a thing to find', far[0] <= coverage_radius, f"farthest {far[0]:.1f} m, on {far[1]}")
        info[f'{d}: estimated play (min)'] = round(play_minutes(ps, pts), 1)
    info['contacts'] = len(cs)
    info['declared edges'] = len(plan.edges)
    info['ways of one moment'] = sum(1 for p in plan.platforms if p.moments != 'AB' or p.after or p.held) + \
        sum(1 for e in plan.edges if e.kind != 'wall' and (e.moments != 'AB' or e.after))
    return res, info


def farthest_from_finds(ps, finds, radius):
    """(the largest distance from a sample of floor to the nearest thing to find, the platform there)."""
    if not finds:
        return (1e9, '-')
    fx = np.array([f.xy for f in finds], float)
    worst = (0.0, '-')
    for p in ps:
        minx, miny, maxx, maxy = p.poly.bounds
        for x in np.arange(minx + 0.5, maxx, 1.0):
            for y in np.arange(miny + 0.5, maxy, 1.0):
                if p.poly.contains(Point(x, y)):
                    d = float(np.hypot(fx[:, 0] - x, fx[:, 1] - y).min())
                    if d > worst[0]:
                        worst = (d, p.id)
    return worst


SECONDS = dict(view=25, story=30, clue=45, reward=45, act=60, person=30, mark=15, way=25, landmark=0, favour=45)


def play_minutes(ps, finds, speed=2.0):
    """A rough estimate: the time spent at each thing to find, and walking every floor once and back at a stroll (twice its length at 2 m/s)."""
    walk = sum(2 * max(p.poly.bounds[2] - p.poly.bounds[0], p.poly.bounds[3] - p.poly.bounds[1]) for p in ps) / speed
    return (walk + sum(SECONDS.get(f.kind, 20) for f in finds)) / 60.0


def format_report(results):
    lines = []; bad = 0
    for name, ok, detail in results:
        bad += not ok
        lines.append(f"  {'pass' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ''))
    return lines, bad
