"""The net of ways: declared joins, and the net as a graph in two moments (reach, loops, dead ends, routes).

joins() needs only NumPy and Shapely and is part of the build; analyse() needs NetworkX and is a check.
"""
import numpy as np
from shapely.geometry import LineString

from . import spec


class Joins:
    """Where ways meet. A way joins what it is pinned to (zs/ze 'on'), what it lists in js/je, and what it crosses (jx)."""

    def __init__(self, ways):
        self.parent = {}
        self.marks = {w['id']: {0, len(w['p']) - 1} for w in ways}     # way id -> indices where it starts, ends or meets another
        self.joined = {w['id']: set() for w in ways}                   # way id -> indices where a declared join sits
        self.issues = []                                               # plan faults found while joining

    def find(self, a):
        while self.parent.setdefault(a, a) != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def joins(t):
    ways = t['ways']; by = {w['id']: w for w in ways}
    J = Joins(ways)

    def nearest(w, pt):
        return int(np.argmin(np.hypot(*(w['p'] - pt).T)))

    def meet(a, ia, b, jb):
        for w, i in ((a, ia), (b, jb)):
            J.marks[w['id']].add(i); J.joined[w['id']].add(i)
        J.union((a['id'], ia), (b['id'], jb))

    def join(a, ia, bid):
        b = by[bid]; j = nearest(b, a['p'][ia])
        if j <= 4:
            j = 0
        elif j >= len(b['p']) - 5:
            j = len(b['p']) - 1
        meet(a, ia, b, j)
        dz = abs(a['z'][ia] - b['z'][j]); dd = float(np.hypot(*(a['p'][ia] - b['p'][j])))
        if dz > spec.JOIN_STEP_M:
            J.issues.append(f"height gap {dz:.1f} m where {a['id']} meets {bid}")
        if dd > spec.JOIN_GAP_M:
            J.issues.append(f"{a['id']} is {dd:.1f} m from {bid} where it should join")

    for a in ways:
        for end, key, pin in ((0, 'js', 'zs'), (len(a['p']) - 1, 'je', 'ze')):
            ids = list(a.get(key, []))
            if isinstance(a.get(pin), tuple):
                ids.append(a[pin][1])
            for bid in dict.fromkeys(ids):
                join(a, end, bid)
        for bid in a.get('jx', []):
            b = by[bid]; x = LineString(a['p']).intersection(LineString(b['p']))
            if x.geom_type == 'Point':
                pt = np.array([x.x, x.y]); i = nearest(a, pt); j = nearest(b, pt)
                meet(a, i, b, j)
                if abs(a['z'][i] - b['z'][j]) > spec.JOIN_STEP_M:
                    J.issues.append(f"height gap {abs(a['z'][i] - b['z'][j]):.1f} m where {a['id']} crosses {bid}")
            else:
                J.issues.append(f"{a['id']} does not cross {bid}")
    return J


# ---------------------------------------------------------------------------------------------------- the places of the net

def nodes(t, J):
    """The places where ways meet or end: {node: (x, y, z)} and, for each way, the node at each of its marks."""
    pos = {}
    for w in t['ways']:
        for i in sorted(J.marks[w['id']]):
            pos.setdefault(J.find((w['id'], i)), (float(w['p'][i][0]), float(w['p'][i][1]), float(w['z'][i])))
    return pos


# ---------------------------------------------------------------------------------------------------- checks (NetworkX)

def graph(t, J):
    """The net as a multigraph: nodes are the places where ways meet or end, edges are stretches of a way."""
    import networkx as nx
    G = nx.MultiGraph(); pos = {}
    for w in t['ways']:
        ms = sorted(J.marks[w['id']])
        for i, j in zip(ms[:-1], ms[1:]):
            if j - i < 1:
                continue
            na, nb = J.find((w['id'], i)), J.find((w['id'], j))
            G.add_edge(na, nb, way=w['id'], open=w['open'], kind=w['kind'], length=float(0.5 * (j - i)), plaza=bool(w.get('plaza')))
            pos[na] = w['p'][i]; pos[nb] = w['p'][j]
    return G, pos


def state_graph(G):
    """States are (node, moment). A move along an edge needs the edge open in that moment; a switch needs the node to touch an edge open in the other."""
    import networkx as nx
    S = nx.DiGraph()
    for u, v, d in G.edges(data=True):
        for m in 'AB':
            if m in d['open']:
                S.add_edge((u, m), (v, m)); S.add_edge((v, m), (u, m))
    for n in G.nodes:
        have = {m for _, _, d in G.edges(n, data=True) for m in d['open']}
        if 'A' in have and 'B' in have:
            S.add_edge((n, 'A'), (n, 'B')); S.add_edge((n, 'B'), (n, 'A'))
    return S


def analyse(t, start_xy=spec.START_QUAY):
    """Reach, loops, dead ends and routes of the net from the quay, as a dict."""
    import networkx as nx
    J = joins(t)
    G, pos = graph(t, J)
    ids = list(pos)
    q = [n for n in ids if any(d['way'] == 'quay_e' for _, _, d in G.edges(n, data=True))]
    start = min(q, key=lambda n: np.hypot(*(pos[n] - np.array(start_xy))))
    S = state_graph(G)
    reach = nx.descendants(S, (start, 'B')) | {(start, 'B')}
    rn = {n for n, m in reach}; rA = {n for n, m in reach if m == 'A'}; rB = {n for n, m in reach if m == 'B'}
    out = dict(G=G, pos=pos, start=start, issues=J.issues, joins=J, nodes=len(G.nodes), edges=len(G.edges))
    out['unreached_ways'] = sorted({d['way'] for u, v, d in G.edges(data=True) if u not in rn and v not in rn})

    def rank(H):
        H = nx.Graph(H)
        return H.number_of_edges() - H.number_of_nodes() + nx.number_connected_components(H) if H.number_of_nodes() else 0

    def sub(m):
        return G.edge_subgraph([(u, v, k) for u, v, k, d in G.edges(keys=True, data=True) if m in d['open']])
    out['loops_union'] = rank(G); out['loops_A'] = rank(sub('A')); out['loops_B'] = rank(sub('B'))
    dead = [n for n in G.nodes if G.degree(n) == 1 and n != start]
    out['dead'] = [(n, [d['way'] for _, _, d in G.edges(n, data=True)][0]) for n in dead if not [d for _, _, d in G.edges(n, data=True)][0]['plaza']]
    tgt = min(ids, key=lambda n: np.hypot(*(pos[n] - np.array(spec.LIGHTHOUSE_DOOR))))      # distinct routes to the foot of the lighthouse: edge-disjoint paths
    C = nx.DiGraph()
    for u, v, d in S.edges(data=True):
        C.add_edge(u, v, capacity=1 if u[0] != v[0] else 1000)
    for m in 'AB':
        C.add_edge((tgt, m), 'T', capacity=1000)
    try:
        out['routes_to_light'] = nx.maximum_flow_value(C, (start, 'B'), 'T')
    except nx.NetworkXError:
        out['routes_to_light'] = 0
    Gs = nx.Graph()                                                                         # the loops, and what each holds of the two moments
    for u, v, d in G.edges(data=True):
        if u == v:
            continue
        if Gs.has_edge(u, v):
            Gs[u][v]['open'] += d['open']; Gs[u][v]['length'] = min(Gs[u][v]['length'], d['length'])
        else:
            Gs.add_edge(u, v, open=d['open'], length=d['length'], way=d['way'])
    kinds = {'A only': 0, 'B only': 0, 'either': 0, 'needs a switch': 0}; detail = []
    for c in nx.minimum_cycle_basis(Gs, weight='length'):
        es = [Gs[c[i]][c[(i + 1) % len(c)]] for i in range(len(c))]
        inA = all('A' in e['open'] for e in es); inB = all('B' in e['open'] for e in es)
        k = 'either' if inA and inB else 'A only' if inA else 'B only' if inB else 'needs a switch'
        kinds[k] += 1
        ways_ = sorted({e['way'] for e in es})
        layer = [w_ for w_ in ways_ if w_ in spec.LAYER_CONTENT or any(e['open'] != 'AB' for e in es if e['way'] == w_)]
        detail.append((round(sum(e['length'] for e in es)), k, ways_, layer))
    out['loop_kinds'] = kinds; out['loops_detail'] = detail
    H = nx.DiGraph()                                                                        # the shortest walk from the quay to the lighthouse door, a switch free
    for u, v, d in G.edges(data=True):
        for m in 'AB':
            if m in d['open']:
                for a_, b_ in ((u, v), (v, u)):
                    if not H.has_edge((a_, m), (b_, m)) or H[(a_, m)][(b_, m)]['w'] > d['length']:
                        H.add_edge((a_, m), (b_, m), w=d['length'], way=d['way'])
    for u, v in S.edges():
        if u[0] == v[0] and u[1] != v[1]:
            H.add_edge(u, v, w=0.0, way='switch')
    try:
        path = nx.shortest_path(H, (start, 'B'), (tgt, 'B'), weight='w')
        out['walk_light'] = sum(H[a_][b_]['w'] for a_, b_ in zip(path[:-1], path[1:]))
        out['walk_light_switches'] = sum(1 for a_, b_ in zip(path[:-1], path[1:]) if H[a_][b_]['way'] == 'switch')
    except nx.NetworkXNoPath:
        out['walk_light'] = out['walk_light_switches'] = None
    out['reach_A'] = rA
    out['reach_B'] = rB
    return out
