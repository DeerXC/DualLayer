"""A house as triangles: walls, a roof of one of four shapes, windows, doors, bands; the church shell and the bell tower.

The order of the draws from the generator is part of the look: a change that moves a draw moves a house.
"""
import math
import numpy as np

from .. import terrain as T
from ..geo import frame
from .. import spec
from ..mesh import P, plaster
from .blocks import tone
from . import kit as KIT
from .tower import tower_shell

PLASTER = [(0.88, 0.66, 0.38), (0.93, 0.84, 0.66), (0.85, 0.52, 0.40), (0.93, 0.80, 0.45), (0.80, 0.58, 0.52),
           (0.83, 0.73, 0.56), (0.92, 0.65, 0.42), (0.84, 0.80, 0.72), (0.62, 0.72, 0.64), (0.72, 0.44, 0.32),
           (0.90, 0.74, 0.55), (0.78, 0.64, 0.46)]


SHUTTER = [(0.24, 0.44, 0.34), (0.24, 0.36, 0.56), (0.45, 0.30, 0.20), (0.90, 0.88, 0.80), (0.62, 0.22, 0.18)]


LIT_WINDOW = (1.0, 0.72, 0.34)


KIND_PLASTER = dict(warehouse=(0.78, 0.66, 0.50), shed=(0.58, 0.48, 0.40), hut=(0.74, 0.76, 0.72), church=(0.86, 0.80, 0.68), tower=(0.86, 0.80, 0.68), hall=(0.82, 0.68, 0.50))


def corners(b):
    """The four corners of a building, from its centre, its direction and its size."""
    tx, ty = b['t']; c = np.array(b['c']); t = np.array([tx, ty]); n = np.array([-ty, tx]); w, d = b['w'], b['d']
    return [c - t * w / 2 - n * d / 2, c + t * w / 2 - n * d / 2, c + t * w / 2 + n * d / 2, c - t * w / 2 + n * d / 2]


def faces_of(b):
    """(a, b, outward normal, normal . front) for each wall of a building."""
    cs = corners(b); ctr = np.array(b['c']); f = np.array(b['front'])
    out = []
    for i in range(4):
        a, bb = np.array(cs[i]), np.array(cs[(i + 1) % 4])
        e = bb - a; nrm = np.array([e[1], -e[0]]); nrm /= np.linalg.norm(nrm)
        if nrm @ ((a + bb) / 2 - ctr) < 0:
            nrm = -nrm
        out.append((a, bb, nrm, float(nrm @ f)))
    return out


def drawn(mesh, role, a, b, c, d, col, e=0.0, k=0.5, spec=0.0):
    """A quad that is drawn and not stood on (a window, a frame, a door plate, a sill)."""
    with mesh.part(role, False):
        mesh.quad(a, b, c, d, col, e, k, spec)


def drawn_box(mesh, role, c, size, ang, col, topcol=None, e=0.0, k=0.5):
    """A box that is drawn and not stood on (a band, a cornice, a balcony)."""
    with mesh.part(role, False):
        mesh.box(c, size, ang, col, topcol, e, k)


def windows(mesh, A, B_, nrm, z0, storeys, rng, lit_p, door, bay=2.0, ground_h=3.0, upper_h=3.0, shutter=None, wp=1.0, dressed=False):
    """Windows on one wall from corner A to corner B_ (xy), outward normal nrm; with `door` a door in one bay of the ground floor; `dressed`: as parts/kit.py draws them
    (the same draws from the generator, so the same windows lit and the same shutters)."""
    A = np.array(A); B_ = np.array(B_); L = np.linalg.norm(B_ - A)
    u = (B_ - A) / L
    nb = max(1, int((L - 0.8) / bay))
    off = (L - nb * bay) / 2 + bay / 2
    doorbay = rng.integers(0, nb) if door else -1
    frame = tuple(np.array(P['stone']) * 1.1)
    sill_col = tuple(np.array(P['stone']) * 0.95)
    for s in range(storeys):
        zb = z0 + (0 if s == 0 else ground_h + (s - 1) * upper_h)
        for k in range(nb):
            c = A + u * (off + k * bay)
            if s == 0 and k == doorbay:
                dcol = tuple(np.array(P['wood']) * rng.uniform(0.7, 1.2))
                if dressed:
                    KIT.dressed_door(mesh, c, u, nrm, zb, dcol)
                    continue
                p0 = c - u * 0.55 + nrm * 0.04; p1 = c + u * 0.55 + nrm * 0.04
                drawn(mesh, 'wood', (*p0, zb), (*p1, zb), (*p1, zb + 2.15), (*p0, zb + 2.15), dcol, 0, 0.3)
                continue
            if rng.random() > wp:
                continue
            wz = zb + 0.9 + (0.3 if s > 0 else 0.4)
            hw, hh = 0.42, 0.62
            lit = rng.random() < lit_p
            if dressed:
                KIT.dressed_window(mesh, c, u, nrm, wz, hw, hh, lit, LIT_WINDOW if lit else P['glass'], shutter if shutter is not None and rng.random() < 0.8 else None, frame, sill_col)
                continue
            f0 = c - u * (hw + 0.09) + nrm * 0.035; f1 = c + u * (hw + 0.09) + nrm * 0.035
            drawn(mesh, 'stone', (*f0, wz - 0.08), (*f1, wz - 0.08), (*f1, wz + 2 * hh + 0.12), (*f0, wz + 2 * hh + 0.12), frame, 0, 0.3)
            p0 = c - u * hw + nrm * 0.06; p1 = c + u * hw + nrm * 0.06
            if lit:
                drawn(mesh, 'lit', (*p0, wz), (*p1, wz), (*p1, wz + 2 * hh), (*p0, wz + 2 * hh), LIT_WINDOW, 1.0, 0.2, 0)
            else:
                drawn(mesh, 'glass', (*p0, wz), (*p1, wz), (*p1, wz + hh * 1.05), (*p0, wz + hh * 1.05), P['glass'], 0, 0.2, 0.3)
                drawn(mesh, 'glass', (*p0, wz + hh * 1.05), (*p1, wz + hh * 1.05), (*p1, wz + 2 * hh), (*p0, wz + 2 * hh), (0.42, 0.40, 0.52), 0, 0.2, 0.3)
                m0 = c - u * 0.025 + nrm * 0.07; m1 = c + u * 0.025 + nrm * 0.07     # a mullion
                drawn(mesh, 'stone', (*m0, wz), (*m1, wz), (*m1, wz + 2 * hh), (*m0, wz + 2 * hh), frame, 0, 0.3)
            l0 = c - u * (hw + 0.2) + nrm * 0.12; l1 = c + u * (hw + 0.2) + nrm * 0.12      # lintel
            drawn(mesh, 'stone', (*(l0 - nrm * 0.09), wz + 2 * hh + 0.12), (*(l1 - nrm * 0.09), wz + 2 * hh + 0.12), (*l1, wz + 2 * hh + 0.12), (*l0, wz + 2 * hh + 0.12), frame, 0, 0.3)
            if shutter is not None and rng.random() < 0.8:
                for sgn in (-1, 1):
                    q0 = c + u * sgn * (hw + 0.02) + nrm * 0.06; q1 = c + u * sgn * (hw + 0.30) + nrm * 0.06
                    drawn(mesh, 'shutter', (*q0, wz), (*q1, wz), (*q1, wz + 2 * hh), (*q0, wz + 2 * hh), shutter, 0, 0.3)
            sc0 = c - u * (hw + 0.1) + nrm * 0.12; sc1 = c + u * (hw + 0.1) + nrm * 0.12      # sill
            drawn(mesh, 'stone', (*(sc0 - nrm * 0.07), wz - 0.05), (*(sc1 - nrm * 0.07), wz - 0.05), (*sc1, wz - 0.05), (*sc0, wz - 0.05), sill_col, 0, 0.3)


def tower(mesh, b, cs, col, eave):
    """The bell tower: belfry openings, a cornice, a stone spire, a cross."""
    tx, ty = b['t']; ctr = np.array(b['c']); w_, d_ = b['w'], b['d']
    ang = math.atan2(ty, tx)
    drawn_box(mesh, 'plaster', (ctr[0], ctr[1], eave + 0.15), (w_ + 0.5, d_ + 0.5, 0.35), ang, tuple(np.array(col) * 0.9))
    with mesh.part('roof'):
        mesh.cone(ctr, w_ * 0.78, eave + 0.3, eave + 8.2, P['slate'], n=4, k=0.5)
    drawn_box(mesh, 'iron', (ctr[0], ctr[1], eave + 8.9), (0.12, 0.12, 1.6), 0, P['dark'])
    drawn_box(mesh, 'iron', (ctr[0], ctr[1], eave + 9.2), (0.9, 0.12, 0.12), 0, P['dark'])


def church_walls(mesh, faces, moment, pad):
    """The church: a tall arched door and a rose window on the front, tall narrow lights on the sides."""
    frame = tuple(np.array(P['stone']) * 1.1)
    for (a, bb, nrm, dot) in faces:
        m = (a + bb) / 2; u_ = (bb - a) / np.linalg.norm(bb - a); Lw = float(np.linalg.norm(bb - a))
        if dot > 0.7:
            c0 = (m[0] + nrm[0] * 0.07, m[1] + nrm[1] * 0.07, pad + 6.2)
            rose = lambda ang: (m[0] + nrm[0] * 0.07 + u_[0] * 1.1 * math.cos(ang), m[1] + nrm[1] * 0.07 + u_[1] * 1.1 * math.cos(ang), pad + 6.2 + 1.1 * math.sin(ang))
            lit_rose = moment == 'B'
            with mesh.part('glass', False):
                for k in range(12):
                    mesh.tri(c0, rose(2 * math.pi * k / 12), rose(2 * math.pi * (k + 1) / 12), LIT_WINDOW if lit_rose else P['glass'], 1.0 if lit_rose else 0.0, 0.2)
            for sg in (-1, 1):
                c = m + u_ * sg * 2.6; p0 = c - u_ * 0.25 + nrm * 0.06; p1 = c + u_ * 0.25 + nrm * 0.06
                lit = moment == 'B' and sg > 0
                drawn(mesh, 'glass', (*p0, pad + 2.2), (*p1, pad + 2.2), (*p1, pad + 5.4), (*p0, pad + 5.4), LIT_WINDOW if lit else P['glass'], 1.0 if lit else 0.0, 0.2)
        elif abs(dot) < 0.3:
            nb = max(2, int((Lw - 1.5) / 2.6))
            for k in range(nb):
                c = a + u_ * (0.75 + (k + 0.5) * (Lw - 1.5) / nb); p0 = c - u_ * 0.3 + nrm * 0.06; p1 = c + u_ * 0.3 + nrm * 0.06
                drawn(mesh, 'stone', (*(p0 - u_ * 0.1), pad + 2.2), (*(p1 + u_ * 0.1), pad + 2.2), (*(p1 + u_ * 0.1), pad + 6.5), (*(p0 - u_ * 0.1), pad + 6.5), frame, 0, 0.3)
                lit = moment == 'B' and k % 2 == 0
                drawn(mesh, 'glass', (*p0, pad + 2.3), (*p1, pad + 2.3), (*p1, pad + 6.4), (*p0, pad + 6.4), LIT_WINDOW if lit else P['glass'], 1.0 if lit else 0.0, 0.2)


CHURCH_DOOR = (3.0, 5.0, 3.4)        # the door of the church in its east wall: from y to y, its height


def church_shell(mesh, b, zbot, eave, col):
    """The walls of the church with the door in the wall that faces the square, and a floor: the nave is a room (the way `church_in`)."""
    (cx, cy), w, d = b['c'], b['w'], b['d']
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    th = 0.5
    da, db, dh = CHURCH_DOOR

    def wall(xa, xb, ya, yb, za, zt):
        mesh.box((0.5 * (xa + xb), 0.5 * (ya + yb), 0.5 * (za + zt)), (xb - xa, yb - ya, zt - za), 0.0, col)
    wall(x0, x0 + th, y0, y1, zbot, eave)
    wall(x0 + th, x1 - th, y0, y0 + th, zbot, eave)
    wall(x0 + th, x1 - th, y1 - th, y1, zbot, eave)
    wall(x1 - th, x1, y0, da, zbot, eave)
    wall(x1 - th, x1, db, y1, zbot, eave)
    wall(x1 - th, x1, da, db, b['pad'] + dh, eave)
    with mesh.part('paving'):
        mesh.box((cx, cy, b['pad'] + 0.01), (w - 2 * th, d - 2 * th, 0.02), 0.0, (0.70, 0.64, 0.56))


def roof_ends(b, ov=0.28):
    """The eave corners of a roof, a little beyond the walls."""
    ctr = np.array(b['c'])
    return [np.array(c) + (np.array(c) - ctr) / np.linalg.norm(np.array(c) - ctr) * ov for c in corners(b)]


def plinth(mesh, H, a, b, nrm, pad, col, h=0.56, out=0.16, step=0.5):
    """The plinth of a front wall: a band of stone that runs from the ground in front of the wall up to `h` over the floor, as one surface that follows the ground. It is not a box at the
    height of the floor: on a slope the ground in front of a house falls away from its floor (the street is lower than the floor on the low side), and a box at `pad` hangs in the air with
    a gap under it (22 of 29 houses, up to 6 m: the thin box that the author saw on the wall of a house, floating). The band is cut every `step` metres along the wall, each piece going from
    the ground at its two ends to `pad + h`; where the ground is above the floor the piece is the 0.56 m band as before (it is the ground that is higher).
    A drawn thing (not stood on): the wall under it is solid already."""
    L = float(np.linalg.norm(b - a))
    if L < 0.05:
        return
    u = (b - a) / L
    n = max(1, int(math.ceil(L / step)))
    top = pad + h
    for k in range(n):
        s0, s1 = L * k / n, L * (k + 1) / n
        p0 = a + u * s0; p1 = a + u * s1
        q0 = p0 + nrm * out; q1 = p1 + nrm * out
        g0 = float(T.height_at(H, q0[0], q0[1])); g1 = float(T.height_at(H, q1[0], q1[1]))
        z0 = min(g0, pad) - 0.1; z1 = min(g1, pad) - 0.1                       # the foot of the piece: into the ground in front of the wall
        with mesh.part('stone', False):
            f0 = p0 + nrm * 0.02; f1 = p1 + nrm * 0.02
            mesh.quad((*f0, z0), (*f1, z1), (*f1, top), (*f0, top), col, 0, 0.7)                 # the face on the wall (the wall is behind it)
            mesh.quad((*f0, top), (*f1, top), (*q1, top), (*q0, top), tone(col, 1.15), 0, 0.7)   # the top ledge, out
            mesh.quad((*q0, z0), (*q1, z1), (*q1, top - 0.05), (*q0, top - 0.05), col, 0, 0.7)    # the front, from the ground up to under the ledge


def wall_foot(H, b, hole=None):
    """The height of the foot of the walls of a building: under the lowest ground within 1.2 m of its outline, and under its floor. A wall is an edge that must meet the ground on all its
    sides: a house cut into a slope stands on the high side and, on the low side, on a wall that goes down to the ground (the retaining walls of every hill town), however far that is.
    The only exceptions are the buildings that have something under them on purpose: the church (its crypt, `spec.CRYPT_Z`), which is limited to `spec.WALL_DEPTH_MAX`.
    A wall that stopped short of the ground (4.8 m short, at the worst) was 5 houses of 32 and is what the author saw as a house hanging over a drop."""
    gm = T.ground_min(H, b['poly'], reach=1.2, hole=hole)
    foot = (b['pad'] if gm is None else min(gm, b['pad'])) - 0.3
    if b['kind'] == 'church':
        foot = max(foot, b['pad'] - spec.WALL_DEPTH_MAX)
    return foot


def house(mesh, b, t, moment, rng, lit_p, rr=1.0, dress=None):
    """One building in one moment; `dress`, a generator of its own: the house is dressed (parts/kit.py)."""
    H = t['Hc']
    cs = corners(b)
    pad = b['pad']; eave = b['eave']
    zbot = wall_foot(H, b, t.get('hole'))
    idx = rng.integers(0, len(PLASTER)); rng.uniform(0, 1)       # WHY: the draw of the wear (used for B once) stays, so that a house keeps its shape
    col = plaster(PLASTER[idx], rng)
    if b['kind'] in KIND_PLASTER:
        col = plaster(KIND_PLASTER[b['kind']], rng)
    tx, ty = b['t']
    ctr = np.array(b['c'])
    ang = math.atan2(ty, tx)
    roof = b.get('roof', 'gable')
    rcol = P['roof'][rng.integers(0, len(P['roof']))]
    if b['kind'] == 'shed':
        roof = 'flat'
    ruined = (moment == 'B') and (rr < 0.22) and b['kind'] == 'house'
    if b['kind'] == 'church':
        church_shell(mesh, b, zbot, eave, col)
    elif b['kind'] == 'tower':
        tower_shell(mesh, b, zbot, eave, col)
    else:
        mesh.prism([(c[0], c[1]) for c in cs], zbot, eave, col, col, 0.8, top=False)      # walls
        if dress is not None:
            for i in range(4):
                c0 = np.array(cs[i]); u1 = np.array(cs[(i + 1) % 4]) - c0; u2 = np.array(cs[i - 1]) - c0
                KIT.quoins(mesh, c0, u1 / np.linalg.norm(u1), u2 / np.linalg.norm(u2), pad + 0.6, eave - 0.3, tuple(np.array(P['stone']) * 1.08))
    ov = 0.28
    t_ = np.array([tx, ty]); n_ = np.array([-ty, tx])
    w_, d_ = b['w'], b['d']
    if b['kind'] == 'tower':
        tower(mesh, b, cs, col, eave)
        return
    if roof == 'flat':
        with mesh.part('plaster'):
            mesh.quad(*[(c[0], c[1], eave) for c in cs], tuple(np.array(P['flat']) * rng.uniform(0.9, 1.1)), 0, 0.9)
            for i in range(4 if b['kind'] != 'shed' else 0):     # parapet (a roof that is walked has none on its back, which is the lane or the way it joins)
                if b.get('walk') and i == 2:
                    continue
                a, bb = np.array(cs[i]), np.array(cs[(i + 1) % 4])
                m = (a + bb) / 2; L = np.linalg.norm(bb - a)
                mesh.box((m[0], m[1], eave + 0.35), (L, 0.22, 0.7), math.atan2(*(bb - a)[::-1]), col)
        if rng.random() < 0.35 and b['w'] > 4 and not b.get('walk'):      # roof-terrace pergola or water tank
            p = ctr + t_ * rng.uniform(-1, 1) + n_ * rng.uniform(-1, 1)
            drawn_box(mesh, 'wood', (p[0], p[1], eave + 0.7), (0.9, 0.9, 1.0), ang, P['wood'])
            for su in (-0.38, 0.38):                                                          # on four legs down to the roof
                for sv in (-0.38, 0.38):
                    q = p + t_ * su + n_ * sv
                    drawn_box(mesh, 'wood', (q[0], q[1], eave + 0.1), (0.08, 0.08, 0.2), ang, tone(P['wood'], 0.7))
    elif roof in ('gable', 'hip', 'shed'):
        along = b.get('ridge') == 'along' or (roof == 'gable' and w_ >= d_ * 0.9 and rng.random() < 0.8) or (roof == 'gable' and d_ > w_ * 1.1 and rng.random() < 0.1)
        if b['kind'] == 'house' and w_ < 5.0 and rng.random() < 0.5:
            along = False
        pitch = math.radians(rng.uniform(22, 30))
        with mesh.part('roof'):
            if roof == 'hip' or b['kind'] == 'hut':
                hh = min(w_, d_) / 2 * math.tan(pitch) * 0.9
                r_len = max(0.0, abs(w_ - d_) / 2)      # a hipped roof with a short ridge
                ax = t_ if w_ >= d_ else n_
                r0 = ctr - ax * r_len; r1 = ctr + ax * r_len
                e0 = roof_ends(b, ov)
                for i in range(4):
                    a, bb = e0[i], e0[(i + 1) % 4]
                    mid = (a + bb) / 2
                    tgt = r0 if np.linalg.norm(mid - r0) < np.linalg.norm(mid - r1) else r1
                    mesh.tri((*a, eave), (*bb, eave), (*tgt, eave + hh), rcol, 0, 0.9)
            elif roof == 'shed':
                e0 = roof_ends(b, ov)
                hz = d_ * 0.35
                f = np.array(b['front'])      # the high side is the back, away from the street
                hz_ = [(hz if (np.array(c) - ctr) @ f < 0 else 0.0) for c in e0]
                mesh.quad(*[(e0[i][0], e0[i][1], eave + hz_[i]) for i in range(4)], rcol, 0, 0.9)
                with mesh.part('plaster'):
                    for i in range(4):      # wall triangles close the sides
                        a, bb = np.array(cs[i]), np.array(cs[(i + 1) % 4])
                        ha = hz if (a - ctr) @ f < 0 else 0.0; hb = hz if (bb - ctr) @ f < 0 else 0.0
                        if ha != hb or ha > 0:
                            mesh.quad((*a, eave), (*bb, eave), (*bb, eave + hb), (*a, eave + ha), col, 0, 0.8)
            else:
                ax_, cr, half, L = (t_, n_, d_ / 2, w_ / 2) if along else (n_, t_, w_ / 2, d_ / 2)
                hh = (half + ov) * math.tan(pitch)
                e = half + ov
                A0 = ctr - ax_ * (L + ov) - cr * e; A1 = ctr + ax_ * (L + ov) - cr * e
                B0 = ctr - ax_ * (L + ov) + cr * e; B1 = ctr + ax_ * (L + ov) + cr * e
                R0 = ctr - ax_ * (L + ov); R1 = ctr + ax_ * (L + ov)
                if not ruined:
                    mesh.quad((*A0, eave), (*A1, eave), (*R1, eave + hh), (*R0, eave + hh), rcol, 0, 0.9)
                    mesh.quad((*B1, eave), (*B0, eave), (*R0, eave + hh), (*R1, eave + hh), tuple(np.array(rcol) * 0.97), 0, 0.9)
                else:      # B: one side of the roof gone, the rafters black against the sky
                    mesh.quad((*A0, eave), (*A1, eave), (*R1, eave + hh), (*R0, eave + hh), rcol, 0, 0.9)
                    with mesh.part('wood', False):
                        for k in range(5):
                            s_ = -L + (k + 0.5) * (2 * L / 5)
                            p0 = ctr + ax_ * s_ + cr * e; p1 = ctr + ax_ * s_
                            mesh.box(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, eave + hh / 2), (0.12, 0.12, 0.12), 0, P['dark'])
                if dress is not None:
                    KIT.dressed_gable(mesh, ctr, ax_, cr, L, half, ov, eave, hh, rcol, ruined, pad + 0.3, dress)
                with mesh.part('plaster'):
                    for sg in (-1, 1):      # gable ends in the wall colour
                        a = ctr + ax_ * L * sg - cr * half; bb = ctr + ax_ * L * sg + cr * half; r = ctr + ax_ * L * sg
                        mesh.tri((*a, eave), (*bb, eave), (*r, eave + half * math.tan(pitch)), col, 0, 0.8)
                    if rng.random() < 0.6:      # chimney
                        p = ctr + ax_ * rng.uniform(-L * 0.6, L * 0.6) + cr * rng.uniform(-0.3, 0.3)
                        mesh.box((p[0], p[1], eave + hh + 0.5), (0.55, 0.55, 1.4), ang, tuple(np.array(col) * 0.85), tuple(np.array(P['dark'])))
                        if dress is not None:                                         # a cap on two stones and two pots
                            drawn_box(mesh, 'stone', (p[0], p[1], eave + hh + 1.25), (0.72, 0.72, 0.1), ang, P['stone'])
                            for sp in (-0.14, 0.14):
                                q = p + ax_ * sp
                                drawn_box(mesh, 'stone', (q[0], q[1], eave + hh + 1.42), (0.14, 0.14, 0.24), ang, (0.7, 0.42, 0.3))
    f = np.array(b['front'])
    sto = b['storeys']
    ground_h = (eave - pad) / sto
    shut = SHUTTER[rng.integers(0, len(SHUTTER))] if rng.random() < 0.8 else None
    faces = faces_of(b)
    if b['kind'] == 'church':
        church_walls(mesh, faces, moment, pad)
    else:
        for (a, bb, nrm, dot) in faces:
            if dot > 0.7:
                windows(mesh, a, bb, nrm, pad, sto, rng, lit_p, True, ground_h=ground_h, upper_h=ground_h, shutter=shut, dressed=dress is not None)
            elif abs(dot) < 0.3:
                windows(mesh, a, bb, nrm, pad, sto, rng, lit_p * 0.5, False, bay=2.4, ground_h=ground_h, upper_h=ground_h, shutter=shut, wp=0.55, dressed=dress is not None)
    for (a, bb, nrm, dot) in faces:      # plinth, floor bands and cornice on the front
        if dot > 0.7 and b['kind'] not in ('shed', 'church'):
            m = (a + bb) / 2; Lw = np.linalg.norm(bb - a); angf = math.atan2(*(bb - a)[::-1])
            lightc = tuple(np.clip(np.array(col) * 1.08 + 0.03, 0, 1))
            plinth(mesh, H, a, bb, nrm, pad, tuple(np.array(P['stone']) * 0.88))
            for s_ in range(1, sto):
                drawn_box(mesh, 'plaster', (m[0] + nrm[0] * 0.08, m[1] + nrm[1] * 0.08, pad + s_ * ground_h), (Lw + 0.02, 0.18, 0.16), angf, lightc)
            if dress is None:
                drawn_box(mesh, 'plaster', (m[0] + nrm[0] * 0.18, m[1] + nrm[1] * 0.18, eave - 0.12), (Lw + 0.3, 0.42, 0.26), angf, lightc)
            else:                                                                     # a cornice of two steps: a deep band under a deeper one
                o0, h0, o1, h1 = spec.KIT['cornice']
                drawn_box(mesh, 'plaster', (m[0] + nrm[0] * o1 / 2, m[1] + nrm[1] * o1 / 2, eave - h0 - h1 / 2), (Lw + 0.1, o1, h1), angf, tone(lightc, 0.95))
                drawn_box(mesh, 'plaster', (m[0] + nrm[0] * o0 / 2, m[1] + nrm[1] * o0 / 2, eave - h0 / 2), (Lw + 0.3, o0, h0), angf, lightc)
    if b['kind'] == 'house' and sto >= 2 and rng.random() < 0.28 and w_ > 4.8:      # a balcony on the front of some houses
        a, bb, nrm, _ = max(faces, key=lambda x: x[3])
        m = (a + bb) / 2
        z = pad + ground_h + 0.05
        drawn_box(mesh, 'stone', (m[0] + nrm[0] * 0.55, m[1] + nrm[1] * 0.55, z), (min(2.8, w_ - 1.5), 1.0, 0.12), math.atan2(ty, tx), P['stone'])
        drawn_box(mesh, 'iron', (m[0] + nrm[0] * 1.0, m[1] + nrm[1] * 1.0, z + 0.55), (min(2.8, w_ - 1.5), 0.06, 1.0), math.atan2(ty, tx), tuple(np.array(P['dark']) * 1.5))
