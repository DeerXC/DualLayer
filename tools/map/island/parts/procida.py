"""A house of the prototype (docs/DESIGN.md 6.9, 6.12): Procida's Marina Corricella. Numbers in spec.PROCIDA.

    masses    a front cell and a back cell, the front a storey lower where the reach allows (the roof of one is the terrace of the next); their outer edges cut (chamfered)
    walls     each face built with its openings as real holes, so that every window and the arch lie back in the wall and cast their own shadow; the white round an
              opening and the darker band at the foot are parts of the face, not quads laid on it
    arch      the tall arch of the ground floor on the harbour, its doors at the back of it
    terraces  flat roofs behind parapets with a round coping; on some a vaulted room; a chimney

The walls, the reveals, the terraces and the parapets are solid; shutters, sills, copings and the ring of the arch are drawn. A terrace is never in reach (lots.clear_roofs with
spec.PROCIDA reach), and the plan decides the roofs (lots.terraces).
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from .blocks import Frame, tone

G = spec.PROCIDA


def out_quad(mesh, p0, p1, p2, p3, col, want, e=0.0, k=0.6):
    """A quad wound so that it faces `want` (the mesh's faces are seen counter-clockwise from the side they face)."""
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    if np.cross(p1 - p0, p2 - p0) @ np.asarray(want, float) < 0:
        p0, p1, p2, p3 = p3, p2, p1, p0
    mesh.quad(tuple(p0), tuple(p1), tuple(p2), tuple(p3), col, e, k)


def out_tri(mesh, p0, p1, p2, col, want, e=0.0, k=0.6):
    p0, p1, p2 = (np.asarray(p, float) for p in (p0, p1, p2))
    if np.cross(p1 - p0, p2 - p0) @ np.asarray(want, float) < 0:
        p1, p2 = p2, p1
    mesh.tri(tuple(p0), tuple(p1), tuple(p2), col, e, k)


def arc(sc, spring, r, n=10):
    """The points (s, z) of a half circle over the springing line, from its left foot to its right foot."""
    return [(sc + r * math.cos(a), spring + r * math.sin(a)) for a in np.linspace(math.pi, 0.0, n + 1)]


def wall(mesh, a, u, n, L, z0, z1, col, base_z, holes):
    """One face of a wall: from the point `a` (x, y) along the unit vector u for L metres, from z0 to z1, its outward normal n. `holes`: openings, each a dict with s0, s1, z0, z1
    (along the face from `a`), border (a band of white round it), depth, arch (the radius of a round head, whose top is z1, or 0), back (role, colour) and reveal (colour).

    The face is cut into a grid by the edges of the openings and of their borders, and each cell is drawn in the colour of what it is: the opening (left out), the border, the band at
    the foot, or the wall. A round head is a rectangle in the grid with the corners above its curve filled in again."""
    a = np.asarray(a, float); u = np.asarray(u, float); n = np.asarray(n, float)
    u3, n3 = np.array([*u, 0.0]), np.array([*n, 0.0])

    def at(s, z, depth=0.0):
        return np.array([*(a + u * s - n * depth), z])

    ss, zs = {0.0, L}, {z0, z1}
    if z0 < base_z < z1:
        zs.add(base_z)
    for h in holes:
        b = h['border']
        ss |= {h['s0'], h['s1'], h['s0'] - b, h['s1'] + b}
        zs |= {h['z0'], h['z1'], h['z0'] - b, h['z1'] + b}
    ss = sorted(s for s in ss if 0.0 <= s <= L); zs = sorted(z for z in zs if z0 <= z <= z1)
    white = G['white']
    for i in range(len(ss) - 1):
        for j in range(len(zs) - 1):
            sm, zm = 0.5 * (ss[i] + ss[i + 1]), 0.5 * (zs[j] + zs[j + 1])
            if any(h['s0'] < sm < h['s1'] and h['z0'] < zm < h['z1'] for h in holes):
                continue
            if any(h['border'] and h['s0'] - h['border'] < sm < h['s1'] + h['border'] and h['z0'] - h['border'] < zm < h['z1'] + h['border'] for h in holes):
                c = white
            elif zm < base_z:
                c = tone(col, G['base_tone'])
            else:
                c = col
            out_quad(mesh, at(ss[i], zs[j]), at(ss[i + 1], zs[j]), at(ss[i + 1], zs[j + 1]), at(ss[i], zs[j + 1]), c, n3)
    for h in holes:
        dd, r = h['depth'], h['arch']
        top = h['z1'] - r                                                              # the springing line of a round head; the top of a square one
        rc = h['reveal']
        out_quad(mesh, at(h['s0'], h['z0']), at(h['s0'], top), at(h['s0'], top, dd), at(h['s0'], h['z0'], dd), rc, u3)
        out_quad(mesh, at(h['s1'], h['z0']), at(h['s1'], top), at(h['s1'], top, dd), at(h['s1'], h['z0'], dd), rc, -u3)
        out_quad(mesh, at(h['s0'], h['z0']), at(h['s1'], h['z0']), at(h['s1'], h['z0'], dd), at(h['s0'], h['z0'], dd), tone(rc, 0.9), np.array([0.0, 0.0, 1.0]))
        role, back = h['back']
        lit = role == 'lit'
        with mesh.part('glass' if lit else role, True):
            out_quad(mesh, at(h['s0'], h['z0'], dd), at(h['s1'], h['z0'], dd), at(h['s1'], top, dd), at(h['s0'], top, dd), back, n3, 1.0 if lit else 0.0)
        if not r:
            out_quad(mesh, at(h['s0'], top), at(h['s1'], top), at(h['s1'], top, dd), at(h['s0'], top, dd), tone(rc, 0.8), np.array([0.0, 0.0, -1.0]))
            continue
        sc = 0.5 * (h['s0'] + h['s1'])
        pts = arc(sc, top, r)
        centre = at(sc, top)
        for (s_a, z_a), (s_b, z_b) in zip(pts, pts[1:]):
            pa, pb = at(s_a, z_a), at(s_b, z_b)
            out_quad(mesh, pa, pb, at(s_b, z_b, dd), at(s_a, z_a, dd), tone(rc, 0.85), centre - 0.5 * (pa + pb))     # the soffit, facing the middle of the arch
            out_quad(mesh, pa, pb, at(s_b, h['z1']), at(s_a, h['z1']), col, n3)                                       # the wall over the curve
            with mesh.part(role, True):
                out_tri(mesh, at(sc, top, dd), at(s_a, z_a, dd), at(s_b, z_b, dd), back, n3)                         # the back, up into the head


def mass(mesh, f, u0, u1, v0, v1, z0, z1, col, base_z, cut, holes=None):
    """A box of wall in the frame f of a building, from (u0, v0) to (u1, v1) and z0 to z1, its corners cut where `cut` says (front left, front right, back right, back left);
    `holes` {face: openings}, face 0 the front (v0), 1 the right (u1), 2 the back (v1), 3 the left (u0), each opening measured from the corner the face starts at.
    Returns the outline as a list of (x, y) and, for each of its edges, the face it belongs to (None for a cut)."""
    holes = holes or {}
    c = G['chamfer']
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    pts = [f.pt(*p) for p in uv]
    starts, ends = [], []
    for k in range(4):
        p, q = pts[k], pts[(k + 1) % 4]
        d = (q - p) / np.linalg.norm(q - p)
        starts.append(p + d * c if cut[k] else p)
        ends.append(q - d * c if cut[(k + 1) % 4] else q)
    outline, faces = [], []
    with mesh.part('plaster'):
        for k in range(4):
            if cut[k]:                                                                 # the cut before this face, from the end of the last one
                a, b = ends[k - 1], starts[k]
                d = (b - a) / np.linalg.norm(b - a)
                wall(mesh, a, d, np.array([d[1], -d[0]]), float(np.linalg.norm(b - a)), z0, z1, col, base_z, [])
                outline.append(a); faces.append(None)
            a, b = starts[k], ends[k]
            L = float(np.linalg.norm(b - a)); d = (b - a) / L
            off = c if cut[k] else 0.0
            hs = [dict(h, s0=h['s0'] - off, s1=h['s1'] - off) for h in holes.get(k, [])]
            wall(mesh, a, d, np.array([d[1], -d[0]]), L, z0, z1, col, base_z, hs)
            outline.append(a); faces.append(k)
    return outline, faces


def roof_terrace(mesh, outline, faces, z, col, skip=()):
    """A flat roof over an outline at z, and a parapet on each of its edges but those of the faces in `skip`, with a round coping."""
    p = G['parapet']
    pts = [np.asarray(q, float) for q in outline]
    ctr = np.mean(pts, axis=0)
    with mesh.part('plaster'):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            out_tri(mesh, (*ctr, z), (*a, z), (*b, z), tone(P['flat'], 1.05), (0.0, 0.0, 1.0), k=0.9)
        for (a, b), face in zip(zip(pts, pts[1:] + pts[:1]), faces):
            if face in skip:
                continue
            L = float(np.linalg.norm(b - a)); d = (b - a) / L; inward = np.array([-d[1], d[0]])
            m = 0.5 * (a + b) + inward * p['thick'] / 2
            mesh.box((m[0], m[1], z + p['h'] / 2), (L, p['thick'], p['h']), math.atan2(d[1], d[0]), col)
    with mesh.part('plaster', False):
        for (a, b), face in zip(zip(pts, pts[1:] + pts[:1]), faces):
            if face in skip:
                continue
            d = (b - a) / np.linalg.norm(b - a); inward = np.array([-d[1], d[0]])
            mesh.tube((*(a + inward * p['thick'] / 2), z + p['h']), (*(b + inward * p['thick'] / 2), z + p['h']), p['coping'], p['coping'], G['white'], n=6)


def vaulted_room(mesh, f, u0, u1, v0, v1, z, col):
    """A small room on a terrace under a barrel vault whose axis runs front to back, a round-headed door in its front."""
    wall_h = G['room']['wall']
    r = (u1 - u0) / 2
    door = dict(s0=r - 0.4, s1=r + 0.4, z0=z, z1=z + wall_h, border=0.0, depth=0.2, arch=0.4, back=('wood', tone(P['wood'], 0.6)), reveal=col)
    mass(mesh, f, u0, u1, v0, v1, z, z + wall_h, col, z - 1.0, (False,) * 4, {0: [door]})
    top = z + wall_h
    uc = 0.5 * (u0 + u1)
    pts = arc(uc, top, r, 12)
    with mesh.part('plaster'):
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):
            mid_u, mid_z = 0.5 * (ua + ub), 0.5 * (za + zb)
            want = np.array([*(f.t * (mid_u - uc)), mid_z - top])
            out_quad(mesh, (*f.pt(ua, v0), za), (*f.pt(ub, v0), zb), (*f.pt(ub, v1), zb), (*f.pt(ua, v1), za), G['white'], want)
            for v, side in ((v0, -1.0), (v1, 1.0)):                                       # the half circles that close its ends
                out_tri(mesh, (*f.pt(uc, v), top), (*f.pt(ua, v), za), (*f.pt(ub, v), zb), col, np.array([*(f.n * side), 0.0]))


def balcony(mesh, f, u, v, z, out):
    """A balcony before a door of the first floor: a slab on the wall and a railing of bars round its edge."""
    B = G['balcony']
    hw = B['width'] / 2
    with mesh.part('stone', False):
        p = f.pt(u, v) + out * (B['out'] / 2)
        mesh.box((p[0], p[1], z - 0.06), (B['width'], B['out'], 0.12), f.ang, G['white'])
    with mesh.part('iron', False):
        c = [f.pt(u - hw + 0.05, v) + out * 0.02, f.pt(u - hw + 0.05, v) + out * (B['out'] - 0.05), f.pt(u + hw - 0.05, v) + out * (B['out'] - 0.05), f.pt(u + hw - 0.05, v) + out * 0.02]
        for a, b in zip(c, c[1:]):
            mesh.tube((*a, z + B['rail']), (*b, z + B['rail']), 0.025, 0.025, P['dark'], n=4)
            L = float(np.linalg.norm(b - a))
            for k in range(int(L / 0.14) + 1):
                q = a + (b - a) * (k / max(1, int(L / 0.14)))
                mesh.tube((*q, z), (*q, z + B['rail']), 0.012, 0.012, P['dark'], n=3, cap=False)


def openings(rng, w, z_floor, gh, kind, lit_p):
    """The openings of one storey across a front of width w whose floor is z_floor: windows (few, not on a grid), or the arches of a loggia. Each is a hole for `wall` and what is drawn
    beside it: (hole, x, the sill's height or None, its shutters: None, 'kept', or 'lost' (gone in B))."""
    W, Lg = G['window'], G['loggia']
    out = []
    if kind == 'loggia':
        n = max(2, int((w - 1.2) / (Lg['width'] + Lg['gap'])))
        r = Lg['width'] / 2
        for k in range(n):
            x = w / 2 + (k - (n - 1) / 2) * (Lg['width'] + Lg['gap'])
            out.append((dict(s0=x - r, s1=x + r, z0=z_floor + Lg['sill'], z1=z_floor + gh - Lg['head'], border=0.0, depth=Lg['depth'], arch=r,
                             back=('plaster', (0.32, 0.27, 0.30)), reveal=G['white']), x, None, None))
        return out
    span = w - 2 * W['margin']
    nwin = max(1, int(round(span / W['every'])))
    xs = [W['margin'] + span * (k + 0.5) / nwin + rng.uniform(-W['jitter'], W['jitter']) for k in range(nwin)]
    keep = [rng.random() >= W['skip'] for _ in xs]
    if not any(keep):
        keep[len(keep) // 2] = True
    door = kind == 'balcony'
    for i, (x, k) in enumerate(zip(xs, keep)):
        lit = rng.random() < lit_p
        lost = rng.random() < 0.3
        if not k:
            continue
        here = door and i == len(xs) // 2
        z0 = z_floor + (0.02 if here else W['sill'])
        z1 = z_floor + (2.2 if here else W['sill'] + W['h'])
        out.append((dict(s0=x - W['half_w'], s1=x + W['half_w'], z0=z0, z1=z1, border=W['border'], depth=W['depth'], arch=0.0,
                         back=('lit', (1.0, 0.72, 0.34)) if lit else ('glass', P['glass']), reveal=G['white'], balcony=here), x, z0, 'lost' if lost else 'kept'))
    return out


def grammar_house(mesh, b, t, moment, rng, lit_p, zbot):
    """One house of the grammar in one moment, its roofs as the plan decided them (lots.terraces). The solids are the same in both moments; B differs in the lights and in
    shutters that are gone."""
    f = Frame(b)
    w, d = b['w'], b['d']
    pad, te = b['pad'], b['eave']
    half = w / 2
    col = G['colours'][rng.integers(0, len(G['colours']))]
    shut = G['shutters'][rng.integers(0, len(G['shutters']))]
    sto = b['storeys']
    gh = (te - pad) / sto
    walk = bool(b.get('walk'))
    if b['lowered']:
        tf, tb = te - gh, te
    else:
        tf, tb = te, te + b['back_rise']
    step = tb - tf > 1.0
    df = d * G['front'] if step else d
    base_z = pad + G['base']
    A = G['arch']
    out = -f.n                                                                         # the front faces away from the frame's normal

    r = min(A['width'], w - A['margin']) / 2                                                   # the arch of the ground floor, in the middle of the front, its doors at its back
    front_holes = [dict(s0=half - r, s1=half + r, z0=pad, z1=pad + gh - A['head'], border=0.0, depth=A['depth'], arch=r, back=('wood', shut), reveal=tone(col, 0.9))]
    upper_holes, drawn = [], []
    floors = [s for s in range(1, sto + (1 if b['back_rise'] else 0))]
    top_floor = floors[-1] if floors else None
    loggia = rng.random() < G['loggia']['p']
    balc = rng.random() < G['balcony']['p']
    for s in floors:
        z_floor = pad + s * gh
        kind = 'loggia' if (loggia and s == top_floor) else 'balcony' if (balc and s == 1) else 'windows'
        for hole, x, sill, shutters in openings(rng, w, z_floor, gh, kind, lit_p):
            if hole['z1'] < tf - 0.3:
                front_holes.append(hole); drawn.append((hole, x, sill, shutters, 0.0))
            elif step and hole['z0'] > tf + 0.3 and hole['z1'] < tb - 0.3:
                upper_holes.append(hole); drawn.append((hole, x, sill, shutters, df))

    if step:
        front, ffaces = mass(mesh, f, -half, half, 0.0, df + G['chamfer'], zbot, tf, col, base_z, (True, True, False, False), {0: front_holes})
        back, bfaces = mass(mesh, f, -half, half, df, d, zbot, tb, col, base_z, (True,) * 4, {0: upper_holes})
        roof_terrace(mesh, front, ffaces, tf, col, skip=(2,))
        roof_terrace(mesh, back, bfaces, tb, col)
        room_v = (df + G['chamfer'] + 0.5, d - 0.5)
    else:
        back, bfaces = mass(mesh, f, -half, half, 0.0, d, zbot, te, col, base_z, (True,) * 4, {0: front_holes})
        room_v = (d * 0.45, d - 0.5)
        if walk:                                                                       # a roof that is walked keeps the roof and parapets the plan walks on (no parapet on its back)
            cs = [f.pt(-half, 0.0), f.pt(half, 0.0), f.pt(half, d), f.pt(-half, d)]
            wp = G['walk_parapet']
            with mesh.part('plaster'):
                mesh.quad(*[(c[0], c[1], te) for c in cs], tone(P['flat'], 1.05), 0, 0.9)
                for i in range(4):
                    if i == 2:
                        continue
                    a, bb = cs[i], cs[(i + 1) % 4]
                    m = (a + bb) / 2; L = float(np.linalg.norm(bb - a))
                    mesh.box((m[0], m[1], te + wp['h'] / 2), (L, wp['thick'], wp['h']), math.atan2(*(bb - a)[::-1]), col)
            with mesh.part('plaster', False):
                for i in range(4):
                    if i != 2:
                        mesh.tube((*cs[i], te + wp['h']), (*cs[(i + 1) % 4], te + wp['h']), wp['coping'], wp['coping'], G['white'], n=6)
        else:
            roof_terrace(mesh, back, bfaces, te, col)
    if not walk:
        if b['room'] and room_v[1] - room_v[0] >= 2.4:
            rw = min(G['room']['width'], w - 1.4)
            vaulted_room(mesh, f, -rw / 2, rw / 2, room_v[0], room_v[1], tb, col)
        with mesh.part('plaster'):                                                     # a chimney at a back corner, white, under a little cap
            p = f.pt(half - 0.7, d - 0.7)
            mesh.box((p[0], p[1], tb + 0.6), (0.45, 0.45, 1.2), f.ang, G['white'])
        with mesh.part('stone', False):
            mesh.box((p[0], p[1], tb + 1.25), (0.62, 0.62, 0.1), f.ang, tone(G['white'], 0.85))

    with mesh.part('plaster', False):                                                  # the ring round the arch, a little proud
        pts = arc(0.0, pad + gh - A['head'] - r, r + A['ring'])
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):
            mesh.tube((*(f.pt(ua, 0.0) + out * 0.03), za), (*(f.pt(ub, 0.0) + out * 0.03), zb), A['ring'], A['ring'], G['white'], n=5)
    W = G['window']
    for hole, x, sill, shutters, v in drawn:
        u = x - half
        if hole.get('balcony'):
            balcony(mesh, f, u, v, hole['z0'], out)
        elif sill is not None:
            with mesh.part('stone', False):                                            # the sill
                p = f.pt(u, v) + out * 0.06
                mesh.box((p[0], p[1], sill - W['border'] - 0.035), (2 * (W['half_w'] + W['border']) + 0.1, 0.12, 0.07), f.ang, G['white'])
        if shutters is None or (shutters == 'lost' and moment == 'B'):
            continue
        hh = hole['z1'] - hole['z0']
        with mesh.part('shutter', False):                                              # the two leaves folded back on the wall beside the white border
            for side in (-1, 1):
                p = f.pt(u + side * (W['half_w'] + W['border'] + W['half_w'] / 2), v) + out * 0.025
                mesh.box((p[0], p[1], hole['z0'] + hh / 2), (W['half_w'], 0.05, hh), f.ang, shut)


def lane_arch(mesh, a):
    """The house over a lane from the quay, or the wall shared by two houses, as lots.arches planned it (in its own frame: o the front-centre, t along the row, n into the hill).
    The arch is a barrel vault from the front to `depth`, its two faces walls over the curve, its top a terrace behind parapets where a house beside it is lower. All solid but the
    ring round the arch on the front."""
    o, t, n = a['o'], a['t'], a['n']
    t3, n3, up = np.array([*t, 0.0]), np.array([*n, 0.0]), np.array([0.0, 0.0, 1.0])
    hws = {-1.0: a['gap'] / 2 + a['sides'][0], 1.0: a['gap'] / 2 + a['sides'][1]}           # how far the block goes west and east of the middle of the gap
    hw = hws[1.0]
    depth, top = a['depth'], a['top']
    col = G['colours'][np.random.default_rng(a['seed']).integers(0, len(G['colours']))]

    def at(u, v, z):
        return np.array([*(o + t * u + n * v), z])

    with mesh.part('plaster'):
        if a['kind'] == 'wall':
            for v, want in ((0.0, -n3), (depth, n3)):
                out_quad(mesh, at(-hws[-1.0], v, a['zbot']), at(hw, v, a['zbot']), at(hw, v, top), at(-hws[-1.0], v, top), col, want)
            out_quad(mesh, at(-hws[-1.0], 0.0, top), at(hw, 0.0, top), at(hw, depth, top), at(-hws[-1.0], depth, top), tone(P['flat'], 1.05), up, k=0.9)
            return
        spring, r = a['spring'], a['r']
        pts = arc(0.0, spring, r, 14)
        for v, want in ((0.0, -n3), (depth, n3)):                                           # the two faces: the wall over the curve and beside it, into the houses
            for (ua, za), (ub, zb) in zip(pts, pts[1:]):
                out_quad(mesh, at(ua, v, za), at(ub, v, zb), at(ub, v, top), at(ua, v, top), col, want)
            for s in (-1.0, 1.0):
                out_quad(mesh, at(s * r, v, spring), at(s * hws[s], v, spring), at(s * hws[s], v, top), at(s * r, v, top), col, want)
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):                                        # the vault, seen from the lane
            mid = np.array([0.5 * (ua + ub), 0.5 * (za + zb) - spring])
            want = t3 * -mid[0] + up * -mid[1]
            out_quad(mesh, at(ua, 0.0, za), at(ub, 0.0, zb), at(ub, depth, zb), at(ua, depth, za), tone(col, 0.85), want)
        for s, eave in zip((-1.0, 1.0), a['eaves']):                                       # a side over a lower house beside it
            if eave < top - 0.05:
                z0 = max(eave, spring)
                out_quad(mesh, at(s * hws[s], 0.0, z0), at(s * hws[s], depth, z0), at(s * hws[s], depth, top), at(s * hws[s], 0.0, top), col, t3 * s)
    outline = [o + t * -hws[-1.0], o + t * hw, o + t * hw + n * depth, o + t * -hws[-1.0] + n * depth]
    skip = tuple(k for k, eave in ((3, a['eaves'][0]), (1, a['eaves'][1])) if eave >= top - 0.05)
    roof_terrace(mesh, outline, [0, 1, 2, 3], top, col, skip=skip)
    with mesh.part('plaster', False):                                                      # the ring round the arch, a little proud of the front
        ring = G['arch']['ring']
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):
            pa = at(ua * (1 + ring / r), -0.03, spring + (za - spring) * (1 + ring / r))
            pb = at(ub * (1 + ring / r), -0.03, spring + (zb - spring) * (1 + ring / r))
            mesh.tube(tuple(pa), tuple(pb), ring, ring, G['white'], n=5)
