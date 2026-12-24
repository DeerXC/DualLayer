"""Solid pieces on the ground that the plan asks for, in a frame that follows a building (or the quay): boxes and ramps given as (u, v) from its front.

A building's frame: u along its tangent (to the east on the quay), v along its normal from the front (the quay side) toward the back (the lane side), z up. Every piece is
solid (the body stands on its top and is stopped by its sides) unless it is made inside `mesh.part(role, False)`.
"""
import math

import numpy as np

from .. import land as L, spec
from ..mesh import P


class Frame:
    """The frame of a building: its front-centre, its tangent and normal."""

    def __init__(self, b):
        self.t = np.array(b['t'], float)
        self.n = np.array([-self.t[1], self.t[0]])
        self.o = np.array(b['c'], float) - self.n * b['d'] / 2
        self.w, self.d = b['w'], b['d']
        self.ang = math.atan2(self.t[1], self.t[0])

    def pt(self, u, v):
        return self.o + self.t * u + self.n * v

    def box(self, mesh, u0, u1, v0, v1, z0, z1, col, topcol=None, k=0.8):
        """A box between two values of u and v and two heights."""
        c = self.pt(0.5 * (u0 + u1), 0.5 * (v0 + v1))
        mesh.box((c[0], c[1], 0.5 * (z0 + z1)), (u1 - u0, v1 - v0, z1 - z0), self.ang, col, topcol, 0.0, k)


def street_lamp(mesh, x, y, z, height, glass):
    """A lamp on a post, as the harbour's are cast: a plinth, a round post that narrows upward, a collar, a lantern of four panes wider at its top
    than at its foot, a pointed cap and a knob. `glass` is the colour of the lit panes. Drawn only:
    a post this thin is nothing a body stands on or is stopped by."""
    iron = P['dark']
    top = z + height
    with mesh.part('iron', False):
        mesh.cyl((x, y), 0.16, 0.12, z, z + 0.35, tone(iron, 1.2), n=8)                                # the plinth
        mesh.tube((x, y, z + 0.35), (x, y, top), 0.06, 0.042, iron, n=8)                              # the post
        mesh.cyl((x, y), 0.085, 0.085, top - 0.08, top, iron, n=8)                                    # the collar under the lantern
        mesh.cyl((x, y), 0.15, 0.2, top + 0.42, top + 0.47, iron, n=4, cap=True)                       # the rim of the cap
        mesh.cone((x, y), 0.25, top + 0.47, top + 0.7, iron, n=4)                                     # the cap
        mesh.tube((x, y, top + 0.68), (x, y, top + 0.8), 0.025, 0.012, iron, n=5)                   # the knob
    with mesh.part('lit', False):
        mesh.cyl((x, y), 0.12, 0.17, top, top + 0.42, glass, n=4, e=1.0)                               # the panes


def timber_pile(mesh, x, y, z0, z1, r, col):
    """A round pile of timber from z0 to z1, a little thinner at its head, the head worn round (a low cone). Where it stands in the sea, a band of weed at the
    water (spec.WATER_Z)."""
    n, top = 10, r * 0.92
    mesh.cyl((x, y), r, top, z0, z1, col, n=n, cap=False)
    mesh.cone((x, y), top, z1, z1 + r * 0.5, tone(col, 0.85), n=n)
    if z0 < spec.WATER_Z < z1:
        mesh.cyl((x, y), r + 0.008, r + 0.006, max(z0, spec.WATER_Z - 0.3), spec.WATER_Z + 0.35, (0.16, 0.2, 0.14), n=n, cap=False)


def bollard(mesh, x, y, z, col):
    """A cast iron bollard on the quay: a plate let into the stone, a body that narrows to a waist, and a head that flares out over it (a line is held under the head)."""
    mesh.cyl((x, y), 0.26, 0.26, z, z + 0.05, tone(col, 0.9), n=12)
    mesh.cyl((x, y), 0.2, 0.16, z + 0.05, z + 0.38, col, n=12, cap=False)
    mesh.cyl((x, y), 0.16, 0.25, z + 0.38, z + 0.48, col, n=12, cap=False)
    mesh.cyl((x, y), 0.25, 0.25, z + 0.48, z + 0.55, col, n=12, capcol=tone(col, 1.4))


def tone(col, f):
    return tuple(np.clip(np.array(col) * f, 0, 1))


def slab(mesh, p0, p1, width, z0, z1, thick, col, topcol=None, k=0.8):
    """A sloped slab: its bottom runs from height z0 at p0 to z1 at p1, `thick` metres thick (vertical), `width` across the line p0 -> p1. Solid sides; a stair, a ramp, a ceiling or a wall that follows a slope."""
    a = np.asarray(p0, float); b = np.asarray(p1, float)
    u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]) * width / 2
    a0, a1, b0, b1 = a - n, a + n, b - n, b + n
    t = topcol or col
    mesh.quad((*a0, z0 + thick), (*a1, z0 + thick), (*b1, z1 + thick), (*b0, z1 + thick), t, 0, k)         # top
    mesh.quad((*a1, z0), (*a0, z0), (*b0, z1), (*b1, z1), col, 0, k)                                         # bottom
    mesh.quad((*a0, z0), (*a0, z0 + thick), (*b0, z1 + thick), (*b0, z1), col, 0, k)                         # the two long sides
    mesh.quad((*a1, z0 + thick), (*a1, z0), (*b1, z1), (*b1, z1 + thick), col, 0, k)
    mesh.quad((*a1, z0), (*a1, z0 + thick), (*a0, z0 + thick), (*a0, z0), col, 0, k)                         # the two ends
    mesh.quad((*b0, z1), (*b0, z1 + thick), (*b1, z1 + thick), (*b1, z1), col, 0, k)


def miter_offsets(p):
    """For a polyline (N, 2): the unit normal (to the left) at each vertex, scaled by 1 / cos(half the turn) so that a line offset by d along it stays d from both neighbouring segments."""
    p = np.asarray(p, float)
    d = np.diff(p, axis=0)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    out = np.empty_like(p)
    out[0], out[-1] = nrm[0], nrm[-1]
    for i in range(1, len(p) - 1):
        m = nrm[i - 1] + nrm[i]
        m = m / max(np.linalg.norm(m), 1e-9)
        out[i] = m / max(float(m @ nrm[i]), 0.35)
    return out


def corner_indices(p, every=2, turn_deg=4.0):
    """The vertices of a polyline to build on: every `every`-th, and every one where the line turns, and both ends."""
    p = np.asarray(p, float)
    d = np.diff(p, axis=0)
    ang = np.arctan2(d[:, 1], d[:, 0])
    turn = np.abs(np.angle(np.exp(1j * np.diff(ang))))
    keep = {0, len(p) - 1}
    keep |= {i for i in range(0, len(p), every)}
    keep |= {i + 1 for i, a in enumerate(turn) if a > np.radians(turn_deg)}
    return sorted(keep)


def prism_along(mesh, p, z, l0, l1, zb, zt, col, topcol=None, k=0.8, caps=True, every=2):
    """A solid swept along a polyline p (N, 2) with heights z (N,): between the lateral offsets l0 and l1 (positive to the left) and from z + zb to z + zt. One continuous surface:
    where the line turns, the faces meet along the mitre, so that there is no step, no gap and no overlap. `caps`: close the two ends. `every`: use every n-th point of p (and every one where the line turns). A turn must have no stations nearer than (l1 - l0) / 2 either side of it, or the mitre folds over itself."""
    p = np.asarray(p, float); z = np.asarray(z, float)
    idx = corner_indices(p, every)
    p, z = p[idx], z[idx]
    m = miter_offsets(p)
    A, B = p + m * l0, p + m * l1                                               # the two edges of the strip
    t = topcol or col
    for i in range(len(p) - 1):
        a0, b0, a1, b1 = A[i], B[i], A[i + 1], B[i + 1]
        mesh.quad((*a0, z[i] + zt), (*a1, z[i + 1] + zt), (*b1, z[i + 1] + zt), (*b0, z[i] + zt), t, 0, k)               # top (up: counter-clockwise from above, l0 on the right of the way)
        mesh.quad((*b0, z[i] + zb), (*b1, z[i + 1] + zb), (*a1, z[i + 1] + zb), (*a0, z[i] + zb), col, 0, k)             # bottom (down)
        mesh.quad((*a0, z[i] + zb), (*a1, z[i + 1] + zb), (*a1, z[i + 1] + zt), (*a0, z[i] + zt), col, 0, k)             # the side at l0 (faces away from l1)
        mesh.quad((*b1, z[i + 1] + zb), (*b0, z[i] + zb), (*b0, z[i] + zt), (*b1, z[i + 1] + zt), col, 0, k)             # the side at l1 (faces away from l0)
    if caps:
        for i, sg in ((0, -1), (len(p) - 1, 1)):
            a, b = A[i], B[i]
            q = ((*a, z[i] + zb), (*b, z[i] + zb), (*b, z[i] + zt), (*a, z[i] + zt))
            mesh.quad(*(q if sg > 0 else q[::-1]), col, 0, k)

def flight_treads(p, z, width, ground, clip=None):
    """The treads of a flight along the line `p` (heights `z` at its ends), as (a0, b0, a1, b1, top, below) each: the corners of its lower edge (left,
    right) and of its upper edge, the height of its top and of the tread before it. land.STAIR holds the numbers.

    The body walks the ground, a ramp (a body of 0.7 m cannot climb treads 0.3 m deep); the treads are drawn on it. Their edges are where the ground along
    the line crosses a whole number of risers, so every riser is the same and a level stretch is one long tread, a landing. Each edge is square to the line
    where it crosses it (the line's direction over `smooth` m), and two neighbours share it: on a curve the treads are wedges that meet, not rectangles
    that gap and overlap. Its sides are lines: the width is `clip` (left, right for each point of p) at its least within `taper` m, not the tread's own. Until 2026-12-14 a tread took its height from
    the nearest cell of the ground (risers from 0 to 0.65 m in one flight), its width from the point of the line beside it, and its two edges from one
    direction."""
    S = L.STAIR
    p = np.asarray(p, float)
    if z[-1] < z[0]:                                                          # from the foot up, whichever way the line was drawn
        p, clip = p[::-1], [(r, l) for l, r in clip[::-1]] if clip else None
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    d_plan = d
    fine = np.linspace(0.0, d[-1], max(2, int(d[-1] / S['sample']) + 1))       # the line the treads follow: the way's, its corners rounded over `round` m
    k = max(1, int(S['round'] / S['sample'] / 2))                             # (a hairpin drawn as a point gave treads that turned on the spot)
    box = np.ones(2 * k + 1) / (2 * k + 1)
    p = np.stack([np.convolve(np.pad(np.interp(fine, d, p[:, c]), k, mode='reflect', reflect_type='odd'), box, mode='valid') for c in (0, 1)], 1)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    at = lambda s: np.array([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])])
    s_ = np.linspace(0.0, d[-1], max(2, int(d[-1] / S['sample']) + 1))
    up = np.array([float(ground(*at(s))) for s in s_])
    k = max(1, int(S['even'] / S['sample'] / 2))                              # the pitch evened over `even` m, as a mason sets a flight on rough ground
    up = np.convolve(np.pad(up, k, mode='reflect', reflect_type='odd'), np.ones(2 * k + 1) / (2 * k + 1), mode='valid')
    up = np.maximum.accumulate(up - up[0]) + 1e-6 * s_                        # the climb along the line, never falling back
    n = max(2, int(round(up[-1] / S['riser'])))
    rr = up[-1] / n
    edge = np.interp(np.arange(n + 1) * rr, up, s_)
    sides = []                                                                # the half width to each side at each edge: the least of `clip` within `taper`
    for k in (0, 1):                                                          # of it, so a flight narrows once to pass a house and its side is one line
        c = np.minimum(width / 2, [q[k] for q in clip]) if clip else np.full(len(d_plan), width / 2)
        s0 = edge * d_plan[-1] / d[-1]
        sides.append(np.array([c[(d_plan >= s - S['taper']) & (d_plan <= s + S['taper'])].min() for s in s0]))
    left, right = float(sides[0].max()), float(sides[1].max())               # (the widest, for the turn: narrowed below where a turn asks it)
    head = []
    for s in edge:
        u = at(min(s + S['smooth'] / 2, d[-1])) - at(max(s - S['smooth'] / 2, 0.0))
        head.append(math.atan2(u[1], u[0]))
    raw = np.unwrap(head)
    while True:                                                               # a turn sharper than the narrow side allows is spread over the treads beside
        head = raw.copy()                                                     # it (`passes` times at most); where that is not enough the flight is narrower,
        most = (np.diff(edge) - S['hold']) / max(left, right)                 # down to `least`: the turn from one edge to the next that leaves `hold` of the
        for _ in range(S['passes']):                                          # going at the narrow side
            if (np.abs(np.diff(head)) <= most + 1e-9).all():
                break
            head[1:-1] = (head[:-2] + 2 * head[1:-1] + head[2:]) / 4
        if (np.abs(np.diff(head)) <= most + 1e-9).all() or max(left, right) <= S['least'] / 2:
            break
        left, right = (max(S['least'] / 2, v - S['narrow']) if v == max(left, right) else v for v in (left, right))
    ends = []
    for s, h, l, r in zip(edge, head, np.minimum(sides[0], left), np.minimum(sides[1], right)):
        nrm = np.array([-math.sin(h), math.cos(h)])
        ends.append((at(s) + nrm * l, at(s) - nrm * r))
    z0 = float(ground(*p[0]))
    out = []
    for k in range(n):
        top = z0 + rr * (k + 0.5) + S['lift']                          # level with the ramp at the tread's middle
        out.append((*ends[k], *ends[k + 1], top, top - rr))
    return out


def stair_dressing(mesh, p, z, width, ground, col=None, topcol=None, clip=None):
    """The look of a flight of stairs over the ramp that the body walks: its treads (`flight_treads`), each level with its riser from the one before, and its sides
    (`flight_sides`; the last tread lies in the ground of the way it reaches). Drawn, not solid: the body never touches it, and stands on the ramp at the height of the tread it is seen on."""
    col = col or (0.62, 0.58, 0.52)
    topcol = topcol or tuple(np.clip(np.array(col) * 1.1, 0, 1))
    treads = flight_treads(p, z, width, ground, clip)
    flight_sides(mesh, treads[:-1], ground, col)
    for a0, b0, a1, b1, zt, zp in treads:
        mesh.quad((*a0, zt), (*a1, zt), (*b1, zt), (*b0, zt), topcol, 0, 0.8)                        # the tread
        mesh.quad((*a0, zp), (*b0, zp), (*b0, zt), (*a0, zt), col, 0, 0.8)                           # the riser


def flight_sides(mesh, treads, ground, col):
    """The two sides of a flight (`flight_treads`), where the ground does not come up to its treads: a face under each end of each tread, from its top down into the
    ground. Where the ground is higher than a tread, the wall of the cut is seen (ground.under_flights). Drawn, not solid."""
    for a0, b0, a1, b1, zt, zp in treads:
        for p, q in ((a1, a0), (b0, b1)):
            foot = min(zp, float(ground(*p)), float(ground(*q))) - L.STAIR['side_under']
            mesh.quad((*p, foot), (*q, foot), (*q, zt), (*p, zt), col, 0, 0.8)


def flight_noses(mesh, treads, col):
    """The edges of the treads of a flight (`flight_treads`): each stands out over its riser, land.STAIR nose (out, high). Seen from below the eye's level a flight shows
    its risers only, all in one light: the light edge and the shade under it are the lines between them. Drawn, not solid."""
    out, high = L.STAIR['nose']
    for a0, b0, a1, b1, zt, _zp in treads:
        a0, b0 = np.asarray(a0), np.asarray(b0)
        along = (b0 - a0) / np.hypot(*(b0 - a0))
        down = np.array([along[1], -along[0]])                                 # square to the edge, down the flight (left to right, seen from the foot)
        a, b, lo = a0 + down * out, b0 + down * out, zt - high
        mesh.quad((*a, lo), (*b, lo), (*b, zt), (*a, zt), col, 0, 0.8)                               # its front
        mesh.quad((*a, zt), (*b, zt), (*b0, zt), (*a0, zt), col, 0, 0.8)                             # its top
        mesh.quad((*a0, lo), (*b0, lo), (*b, lo), (*a, lo), tuple(0.6 * np.array(col)), 0, 0.3)      # its underside
        mesh.quad((*b, lo), (*b0, lo), (*b0, zt), (*b, zt), col, 0, 0.8)                             # its two ends
        mesh.quad((*a0, lo), (*a, lo), (*a, zt), (*a0, zt), col, 0, 0.8)


def emit_block(mesh, b, col):
    """A block of island/solids emitted as a box."""
    mesh.box((0.5 * (b.x0 + b.x1), 0.5 * (b.y0 + b.y1), 0.5 * (b.z0 + b.z1)), (b.x1 - b.x0, b.y1 - b.y0, b.z1 - b.z0), 0.0, col)


def centre_half(b):
    """The centre and the half extents of a block of island/solids, as the boxes of a thing are given."""
    return (0.5 * (b.x0 + b.x1), 0.5 * (b.y0 + b.y1), 0.5 * (b.z0 + b.z1)), (0.5 * (b.x1 - b.x0), 0.5 * (b.y1 - b.y0), 0.5 * (b.z1 - b.z0))
