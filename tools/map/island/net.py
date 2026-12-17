"""The net of ways: declared joins, and the net as a graph (reach, loops, dead ends, routes).

joins() needs only NumPy and Shapely and is part of the build; analyse() needs NetworkX and is a check.
"""
import numpy as np
from shapely.geometry import LineString

from . import spec, ways as Wy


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


def walked(t, state=None):
    """The ways that the island walks: every way of the plan but the closed ones (ways.py); given a prop state (tools/map/dlt.py), only those open in it."""
    return [w for w in t['ways'] if not w.get('closed') and (state is None or Wy.states(w) & state)]


def joins(t, state=None):
    """The joins of the walked ways, or of the ways open in prop state `state` (a join to a way that is not walked is none)."""
    ways = walked(t, state); by = {w['id']: w for w in t['ways']}
    J = Joins(ways)

    def nearest(w, pt):
        return int(np.argmin(np.hypot(*(w['p'] - pt).T)))

    def meet(a, ia, b, jb):
        for w, i in ((a, ia), (b, jb)):
            J.marks[w['id']].add(i); J.joined[w['id']].add(i)
        J.union((a['id'], ia), (b['id'], jb))

    def join(a, ia, bid):
        if bid not in J.marks:
            return
        b = by[bid]
        j = nearest(b, a['p'][ia])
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
            if bid not in J.marks:
                continue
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
    for w in walked(t):
        for i in sorted(J.marks[w['id']]):
            pos.setdefault(J.find((w['id'], i)), (float(w['p'][i][0]), float(w['p'][i][1]), float(w['z'][i])))
    return pos


# ---------------------------------------------------------------------------------------------------- checks (NetworkX)

def graph(t, J, state=None):
    """The net as a multigraph: nodes are the places where ways meet or end, edges are stretches of a way (of the ways open in `state`, as joins)."""
    import networkx as nx
    G = nx.MultiGraph(); pos = {}
    for w in walked(t, state):
        ms = sorted(J.marks[w['id']])
        for i, j in zip(ms[:-1], ms[1:]):
            if j - i < 1:
                continue
            na, nb = J.find((w['id'], i)), J.find((w['id'], j))
            G.add_edge(na, nb, way=w['id'], kind=w['kind'], length=float(0.5 * (j - i)), plaza=bool(w.get('plaza')))
            pos[na] = w['p'][i]; pos[nb] = w['p'][j]
    return G, pos


def quay(G, pos, start_xy):
    """The place of the east quay nearest `start_xy`: where every walk of the checks starts (None when the east quay is not walked)."""
    q = [n for n in pos if any(d['way'] == 'quay_e' for _, _, d in G.edges(n, data=True))]
    return min(q, key=lambda n: np.hypot(*(pos[n] - np.array(start_xy))), default=None)


def unreached(t, state, start_xy=spec.START_QUAY):
    """The walked ways that are not reached from the quay over the ways open in prop state `state` (DESIGN 7.10): a way closed in that state is one of them."""
    import networkx as nx
    J = joins(t, state)
    G, pos = graph(t, J, state)
    start = quay(G, pos, start_xy)
    reach = nx.node_connected_component(G, start) if start is not None else set()
    reached = {d['way'] for u, v, d in G.edges(data=True) if u in reach}
    return sorted(w['id'] for w in walked(t) if w['id'] not in reached)


def analyse(t, start_xy=spec.START_QUAY):
    """Loops, dead ends and routes of the net from the quay, as a dict."""
    import networkx as nx
    J = joins(t)
    G, pos = graph(t, J)
    ids = list(pos)
    start = quay(G, pos, start_xy)
    reach = nx.node_connected_component(G, start)
    out = dict(G=G, pos=pos, start=start, issues=J.issues, joins=J, nodes=len(G.nodes), edges=len(G.edges))
    H = nx.Graph(G)
    out['loops'] = H.number_of_edges() - H.number_of_nodes() + nx.number_connected_components(H)
    dead = [n for n in G.nodes if G.degree(n) == 1 and n != start]
    out['dead'] = [(n, [d['way'] for _, _, d in G.edges(n, data=True)][0]) for n in dead if not [d for _, _, d in G.edges(n, data=True)][0]['plaza']]
    tgt = min(ids, key=lambda n: np.hypot(*(pos[n] - np.array(spec.LIGHTHOUSE_DOOR))))      # distinct routes to the foot of the lighthouse: edge-disjoint paths
    C = nx.DiGraph()
    for u, v in G.edges():
        C.add_edge(u, v, capacity=1); C.add_edge(v, u, capacity=1)
    out['routes_to_light'] = nx.maximum_flow_value(C, start, tgt) if tgt in reach else 0
    Gs = nx.Graph()                                                                         # the loops, each by its shortest stretches
    for u, v, d in G.edges(data=True):
        if u == v:
            continue
        if Gs.has_edge(u, v):
            Gs[u][v]['length'] = min(Gs[u][v]['length'], d['length'])
        else:
            Gs.add_edge(u, v, length=d['length'], way=d['way'])
    detail = []
    for c in nx.minimum_cycle_basis(Gs, weight='length'):
        es = [Gs[c[i]][c[(i + 1) % len(c)]] for i in range(len(c))]
        detail.append((round(sum(e['length'] for e in es)), sorted({e['way'] for e in es})))
    out['loops_detail'] = detail
    try:                                                                                    # the shortest walk from the quay to the lighthouse door
        out['walk_light'] = nx.shortest_path_length(G, start, tgt, weight='length')
    except nx.NetworkXNoPath:
        out['walk_light'] = None
    return out
