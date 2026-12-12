"""Nothing drawn hangs in the air (docs/DESIGN.md 7.10): every piece that is only drawn touches something.

A piece is a set of drawn triangles that share corners (a lamp's post, a crate's batten, a net's strip). It is held when one of these is true:
    - one of its points (its corners and the middles of its triangles) is within REACH of another triangle, or of the ground;
    - one of its edges passes through another triangle (a post through a deck, a rope through a ring);
    - it lies in the water (its lowest point under the water's face: a boat, a pile).
The middles of the triangles are there for a cap wider than the pier under it: its corners stand out past the pier, the middle of its foot lies on it.
checks.py runs it over the whole island in both moments.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from . import spec, terrain as T

REACH = 0.15          # UNITS: metres: nearer than this is touching


def pieces(tri):
    """Labels (one per triangle) of the sets of triangles that share a corner (to a millimetre)."""
    corners = np.round(tri.reshape(-1, 3), 3)
    _, vid = np.unique(corners, axis=0, return_inverse=True)
    vid = vid.reshape(-1, 3)
    n = len(tri)
    rows = np.repeat(np.arange(n), 3)                 # a graph of triangles and corners: a triangle is joined to its three corners
    graph = coo_matrix((np.ones(3 * n), (rows, n + vid.ravel())), shape=(n + vid.max() + 1,) * 2)
    _, label = connected_components(graph, directed=False)
    return label[:n]


def distance_to(p, A, B, C):
    """The distance from the point p to each triangle (A, B, C): to its plane where p falls inside it, else to the nearest of its edges."""
    def to_edge(a, b):
        ab = b - a
        t = np.clip(np.einsum('ij,ij->i', p - a, ab) / np.maximum(np.einsum('ij,ij->i', ab, ab), 1e-12), 0.0, 1.0)
        return np.linalg.norm(a + ab * t[:, None] - p, axis=1)
    nrm = np.cross(B - A, C - A)
    area = np.linalg.norm(nrm, axis=1)
    nrm = nrm / np.maximum(area, 1e-12)[:, None]
    h = np.einsum('ij,ij->i', p - A, nrm)
    q = p - nrm * h[:, None]
    inside = area > 1e-12
    for a, b in ((A, B), (B, C), (C, A)):
        inside &= np.einsum('ij,ij->i', np.cross(b - a, q - a), nrm) >= -1e-6
    return np.where(inside, np.abs(h), np.minimum(np.minimum(to_edge(A, B), to_edge(B, C)), to_edge(C, A)))


def crosses(p0, p1, A, B, C):
    """Does the segment p0..p1 pass through any of the triangles (A, B, C)? (Moller and Trumbore, with the length of the segment as the reach of the ray.)"""
    d = p1 - p0
    e1, e2 = B - A, C - A
    s = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, s)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    w = p0 - A
    u = np.einsum('ij,ij->i', w, s) * inv
    q = np.cross(w, e1)
    v = (q @ d) * inv
    t = np.einsum('ij,ij->i', e2, q) * inv
    return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)).any())


def floating(arrays, H, area):
    """The drawn pieces inside `area` (x0, y0, x1, y1) that touch nothing, as (x, y, z of the lowest point, triangles) each."""
    V, X = arrays[0], arrays[6]
    tri = np.asarray(V, float).reshape(-1, 3, 3)
    x0, y0, x1, y1 = area
    lo, hi = tri.min(axis=1), tri.max(axis=1)
    near = (hi[:, 0] > x0 - 2) & (lo[:, 0] < x1 + 2) & (hi[:, 1] > y0 - 2) & (lo[:, 1] < y1 + 2)
    tri, lo, hi, solid = tri[near], lo[near], hi[near], np.asarray(X, bool)[near]
    cen = tri.mean(axis=1)
    label = pieces(tri)
    label[solid] = -1                                  # a solid is what holds, never what is held
    # WHY sorted: each piece looks only at the triangles whose box meets its own. Sorted by the box's west side, those lie in one run of the
    # list, found by a binary search (no triangle is wider than `wide`), instead of a test of every triangle of the island for every piece.
    by_x = np.argsort(lo[:, 0], kind='stable')
    lo_x = lo[by_x, 0]
    wide = float((hi[:, 0] - lo[:, 0]).max()) if len(tri) else 0.0
    order = np.argsort(label, kind='stable')           # the triangles of each piece side by side
    keys, first = np.unique(label[order], return_index=True)
    out = []
    for k, start, end in zip(keys, first, list(first[1:]) + [len(order)]):
        if k < 0:
            continue
        own = order[start:end]                         # the triangles of this piece
        c = cen[own].mean(axis=0)
        if not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1):
            continue
        pts = np.vstack([tri[own].reshape(-1, 3), cen[own]])
        low = pts[pts[:, 2].argmin()]
        if low[2] < spec.WATER_Z + 0.05:
            continue                                   # in the water
        some = pts[:: max(1, len(pts) // 24)]
        if (some[:, 2] - T.sample(H, some[:, 0], some[:, 1]) <= REACH).any():
            continue                                   # on the ground (or in it)
        plo, phi = pts.min(axis=0) - REACH, pts.max(axis=0) + REACH
        near_x = by_x[np.searchsorted(lo_x, plo[0] - wide):np.searchsorted(lo_x, phi[0], side='right')]
        near_x = near_x[(hi[near_x] >= plo).all(axis=1) & (lo[near_x] <= phi).all(axis=1)]
        other = np.sort(near_x[label[near_x] != k])    # in the order of the list, as before
        A, B, C = tri[other, 0], tri[other, 1], tri[other, 2]
        if len(A) and (any(distance_to(p, A, B, C).min() <= REACH for p in pts)     # stops at the first point that touches
                       or any(crosses(t[i], t[(i + 1) % 3], A, B, C) for t in tri[own] for i in range(3))):
            continue
        out.append((float(low[0]), float(low[1]), float(low[2]), len(own)))
    return out
