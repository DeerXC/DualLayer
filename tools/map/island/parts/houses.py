"""A house as triangles: walls, a roof of one of four shapes, windows, doors, bands; the church shell and the bell tower.

The order of the draws from the generator is part of the look: a change that moves a draw moves a house.
"""
import math
import numpy as np

from .. import land, terrain as T
from ..geo import frame
from .. import spec
from ..mesh import P, plaster
from .blocks import tone
from . import procida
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


def windows(mesh, A, B_, nrm, z0, storeys, rng, lit_p, door, bay, ground_h, upper_h, shutter=None, wp=1.0):
    """Windows on one wall from corner A to corner B_ (xy), outward normal nrm, one in each bay `bay` m wide, each by chance `wp`; with `door` a door in one bay of the
    ground floor. Returns the middle of the door (xy), or None. The sizes in spec.HOUSE window, door; the frame, lintel, sill and shutters round a window and how far
    each stands out of the wall are drawing details."""
    W, Dr = spec.HOUSE['window'], spec.HOUSE['door']
    door_at = None
    A = np.array(A); B_ = np.array(B_); L = np.linalg.norm(B_ - A)
    u = (B_ - A) / L
    nb = max(1, int((L - W['ends']) / bay))
    off = (L - nb * bay) / 2 + bay / 2
    doorbay = rng.integers(0, nb) if door else -1
    frame = tuple(np.array(P['stone']) * 1.1)
    sill_col = tuple(np.array(P['stone']) * 0.95)
    for s in range(storeys):
        zb = z0 + (0 if s == 0 else ground_h + (s - 1) * upper_h)
        for k in range(nb):
            c = A + u * (off + k * bay)
            if s == 0 and k == doorbay:
                p0 = c - u * Dr['half'] + nrm * 0.04; p1 = c + u * Dr['half'] + nrm * 0.04
                drawn(mesh, 'wood', (*p0, zb), (*p1, zb), (*p1, zb + Dr['h']), (*p0, zb + Dr['h']), tuple(np.array(P['wood']) * rng.uniform(0.7, 1.2)), 0, 0.3)
                door_at = c
                continue
            if rng.random() > wp:
                continue
            wz = zb + W['sill'] + (W['lift'][1] if s > 0 else W['lift'][0])
            hw, hh = W['half_w'], W['half_h']
            lit = rng.random() < lit_p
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
            if shutter is not None and rng.random() < W['shutter']:
                for sgn in (-1, 1):
                    q0 = c + u * sgn * (hw + 0.02) + nrm * 0.06; q1 = c + u * sgn * (hw + 0.30) + nrm * 0.06
                    drawn(mesh, 'shutter', (*q0, wz), (*q1, wz), (*q1, wz + 2 * hh), (*q0, wz + 2 * hh), shutter, 0, 0.3)
            sc0 = c - u * (hw + 0.1) + nrm * 0.12; sc1 = c + u * (hw + 0.1) + nrm * 0.12      # sill
            drawn(mesh, 'stone', (*(sc0 - nrm * 0.07), wz - 0.05), (*(sc1 - nrm * 0.07), wz - 0.05), (*sc1, wz - 0.05), (*sc0, wz - 0.05), sill_col, 0, 0.3)
    return door_at


def tower(mesh, b, cs, col, eave):
    """The bell tower: belfry openings, a cornice, a stone spire, a cross."""
    tx, ty = b['t']; ctr = np.array(b['c']); w_, d_ = b['w'], b['d']
    ang = math.atan2(ty, tx)
    drawn_box(mesh, 'plaster', (ctr[0], ctr[1], eave + 0.15), (w_ + 0.5, d_ + 0.5, 0.35), ang, tuple(np.array(col) * 0.9))
    sp = spec.SPIRE
    with mesh.part('roof'):
        mesh.cone(ctr, w_ * sp['r'], eave + sp['foot'], eave + sp['top'], P['slate'], n=4, k=0.5)
    drawn_box(mesh, 'iron', (ctr[0], ctr[1], eave + 8.9), (0.12, 0.12, 1.6), 0, P['dark'])
    drawn_box(mesh, 'iron', (ctr[0], ctr[1], eave + 9.2), (0.9, 0.12, 0.12), 0, P['dark'])


def church_walls(mesh, faces, moment, pad):
    """The church: a tall arched door and a rose window on the front, tall narrow lights on the sides."""
    frame = tuple(np.array(P['stone']) * 1.1)
    zr, rr, nr = spec.CHURCH_WINDOWS['rose']
    fr, sd = spec.CHURCH_WINDOWS['front'], spec.CHURCH_WINDOWS['side']
    for (a, bb, nrm, dot) in faces:
        m = (a + bb) / 2; u_ = (bb - a) / np.linalg.norm(bb - a); Lw = float(np.linalg.norm(bb - a))
        if dot > 0.7:
            c0 = (m[0] + nrm[0] * 0.07, m[1] + nrm[1] * 0.07, pad + zr)
            rose = lambda ang: (m[0] + nrm[0] * 0.07 + u_[0] * rr * math.cos(ang), m[1] + nrm[1] * 0.07 + u_[1] * rr * math.cos(ang), pad + zr + rr * math.sin(ang))
            lit_rose = moment == 'B'
            with mesh.part('glass', False):
                for k in range(nr):
                    mesh.tri(c0, rose(2 * math.pi * k / nr), rose(2 * math.pi * (k + 1) / nr), LIT_WINDOW if lit_rose else P['glass'], 1.0 if lit_rose else 0.0, 0.2)
            z0, z1 = fr['z']
            for sg in (-1, 1):
                c = m + u_ * sg * fr['off']; p0 = c - u_ * fr['half'] + nrm * 0.06; p1 = c + u_ * fr['half'] + nrm * 0.06
                lit = moment == 'B' and sg > 0
                drawn(mesh, 'glass', (*p0, pad + z0), (*p1, pad + z0), (*p1, pad + z1), (*p0, pad + z1), LIT_WINDOW if lit else P['glass'], 1.0 if lit else 0.0, 0.2)
        elif abs(dot) < 0.3:
            nb = max(sd['least'], int((Lw - 1.5) / sd['every']))         # 0.75 m of wall left at each end
            z0, z1 = sd['z']
            for k in range(nb):
                c = a + u_ * (0.75 + (k + 0.5) * (Lw - 1.5) / nb); p0 = c - u_ * sd['half'] + nrm * 0.06; p1 = c + u_ * sd['half'] + nrm * 0.06
                drawn(mesh, 'stone', (*(p0 - u_ * 0.1), pad + 2.2), (*(p1 + u_ * 0.1), pad + 2.2), (*(p1 + u_ * 0.1), pad + 6.5), (*(p0 - u_ * 0.1), pad + 6.5), frame, 0, 0.3)   # its frame
                lit = moment == 'B' and k % 2 == 0
                drawn(mesh, 'glass', (*p0, pad + z0), (*p1, pad + z0), (*p1, pad + z1), (*p0, pad + z1), LIT_WINDOW if lit else P['glass'], 1.0 if lit else 0.0, 0.2)


def church_shell(mesh, b, zbot, eave, col):
    """The walls of the church with the door in the wall that faces the square, and a floor: the nave is a room (the way `church_in`)."""
    (cx, cy), w, d = b['c'], b['w'], b['d']
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    th = spec.CHURCH['wall']
    da, db, dh = spec.CHURCH_DOOR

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


def roof_ends(b, ov):
    """The eave corners of a roof, a little beyond the walls."""
    ctr = np.array(b['c'])
    return [np.array(c) + (np.array(c) - ctr) / np.linalg.norm(np.array(c) - ctr) * ov for c in corners(b)]


def plinth_line(H, b, zbot, door=None):
    """The stone plinth round a house of the plan (DESIGN 7.13; the numbers in land.PLINTH), as segments of `step` m along each wall:
    (wall0, face0, wall1, face1, ground0, ground1, top0, top1, door). The face stands `out` m outside the wall, from the foot of the walls (under the lowest ground
    near the house, so it always goes into the ground: no gap) up to `height` m over the floor or over the ground in front of it, whichever is higher; the house
    no longer cuts the ground round it (world.on_plinth), so the plinth is what meets the ground, at whatever height the ground lies. Each wall's face is longer
    than the wall by `out` at both ends, so the faces of two walls meet at the corner. `door` (the middle of the door, xy): the segments within `door` m of it stop
    at the floor, a step in front of the door."""
    p = land.PLINTH
    pad, out, h = b['pad'], p['out'], p['height']
    segs = []
    for (a, bb, nrm, _dot) in faces_of(b):
        n_ = max(1, int(math.ceil(float(np.linalg.norm(bb - a)) / p['step'])))
        u = (bb - a) / np.linalg.norm(bb - a)
        fa, fb = a + nrm * out - u * out, bb + nrm * out + u * out
        pts = []
        for k in range(n_ + 1):
            f = k / n_
            wall, face = a + (bb - a) * f, fa + (fb - fa) * f
            g = float(T.height_at(H, face[0], face[1]))
            hi = max(float(T.height_at(H, *(fa + (fb - fa) * min(1.0, max(0.0, f + e / n_))))) for e in np.linspace(-1.0, 1.0, 9))
            top = max(pad, hi) + h                                          # over the highest ground of the segments to each side: between two points the ground may
                                                                            # rise over a straight top (the slope of a way's cut beside a house)
            pts.append((wall, face, g, top))
        for k in range(n_):
            (w0, f0, g0, t0), (w1, f1, g1, t1) = pts[k], pts[k + 1]
            at_door = door is not None and np.linalg.norm((w0 + w1) / 2 - door) < p['door']
            if at_door:
                t0 = t1 = pad
            segs.append((w0, f0, w1, f1, g0, g1, t0, t1, at_door))
    return segs


def plinth(mesh, H, b, zbot, door=None):
    """Draws the plinth of plinth_line: a face, the ledge from its top back to the wall and a cheek where the top steps (at the door); and where the ground lies
    more than `deep` under the floor, a foot of rock in front of it, from the foot of the walls up to `deep` under the floor, `rock_out` m out at its top and
    leaning out `rock_batter` m for a metre down, in the beds of the cliffs (land.CLIFF): the house stands on an outcrop, not on a stone wall of 10 to 19 m.
    Drawn things (not stood on): the wall behind them is solid already."""
    p = land.PLINTH
    stone = tuple(np.array(P['stone']) * p['tone']['face'])
    ledge = tone(stone, p['tone']['top'] / p['tone']['face'])
    segs = plinth_line(H, b, zbot, door)
    with mesh.part('stone', False):
        for k, (w0, f0, w1, f1, g0, g1, t0, t1, _d) in enumerate(segs):
            mesh.quad((*f0, zbot), (*f1, zbot), (*f1, t1), (*f0, t0), stone, 0, 0.7)
            mesh.quad((*f0, t0), (*f1, t1), (*w1, t1), (*w0, t0), ledge, 0, 0.7)
            nxt = segs[(k + 1) % len(segs)]
            if np.allclose(nxt[0], w1) and abs(nxt[6] - t1) > 1e-3:              # the top steps here (the door): a cheek closes it
                lo, hi = min(t1, nxt[6]), max(t1, nxt[6])
                mesh.quad((*w1, lo), (*f1, lo), (*f1, hi), (*w1, hi), stone, 0, 0.7)
                mesh.quad((*f1, lo), (*w1, lo), (*w1, hi), (*f1, hi), stone, 0, 0.7)
    pad, ro, bed = b['pad'], p['rock_out'], land.CLIFF['bed']
    beds = [tone(P['rock'], k) for k in land.CLIFF['tone']['beds']]
    with mesh.part('rock', False):
        for (a, bb, nrm, _dot) in faces_of(b):
            n_ = max(1, int(math.ceil(float(np.linalg.norm(bb - a)) / p['step'])))
            u = (bb - a) / np.linalg.norm(bb - a)
            sa, sb = a + nrm * p['out'] - u * p['out'], bb + nrm * p['out'] + u * p['out']
            col = []
            for k in range(n_ + 1):
                f = k / n_
                s_ = sa + (sb - sa) * f
                g = float(T.height_at(H, *(a + (bb - a) * f + nrm * ro)))
                col.append((a + (bb - a) * f, f, pad - p['deep'] if g < pad - p['deep'] else g - 0.2, s_))   # the rock's top: `deep` under the floor; under the ground where the drop is less
            def at(k, z, top):                                                 # the face's point of column k at height z: further out the lower it is (a batter)
                w, f, _t, _s = col[k]
                o = min(ro + p['rock_batter'] * (top - z), p['rock_max'])     # never past the reach of wall_foot: its foot stays under the ground
                return (*(w + nrm * o + u * o * (2 * f - 1)), z)
            for k in range(n_):
                (w0, f0, t0, s0), (w1, f1, t1, s1) = col[k], col[k + 1]
                if t0 < pad - p['deep'] and t1 < pad - p['deep']:            # under the ground at both ends: no drop here
                    continue
                mesh.quad((*s0, t0), (*s1, t1), at(k + 1, t1, t1), at(k, t0, t0), tone(P['rock'], 1.15), 0, 0.9)     # its top, back to the plinth
                m = 0
                while True:                                                    # in beds of land.CLIFF's thickness, lighter and darker in turn, down to the foot of the walls
                    z0a, z1a = t0 - m * bed, t1 - m * bed
                    if min(z0a, z1a) <= zbot:
                        break
                    z0b, z1b = max(zbot, z0a - bed), max(zbot, z1a - bed)
                    mesh.quad(at(k, z0b, t0), at(k + 1, z1b, t1), at(k + 1, z1a, t1), at(k, z0a, t0), beds[m % 2], 0, 0.9)
                    m += 1


def wall_foot(H, b, hole=None):
    """The height of the foot of the walls of a building: under the lowest ground within spec.WALL_FOOT reach of its outline, and under its floor. A wall is an edge that must meet the ground on all its
    sides: a house cut into a slope stands on the high side and, on the low side, on a wall that goes down to the ground (the retaining walls of every hill town), however far that is.
    The only exceptions are the buildings that have something under them on purpose: the church (its crypt, `spec.CRYPT_Z`), which is limited to `spec.WALL_DEPTH_MAX`.
    A wall that stopped short of the ground (4.8 m short, at the worst) was 5 houses of 32 and is what the author saw as a house hanging over a drop."""
    gm = T.ground_min(H, b['poly'], reach=spec.WALL_FOOT['reach'], hole=hole)
    foot = (b['pad'] if gm is None else min(gm, b['pad'])) - spec.WALL_FOOT['under']
    if b['kind'] == 'church':
        foot = max(foot, b['pad'] - spec.WALL_DEPTH_MAX)
    return foot


def house(mesh, b, t, moment, rng, lit_p, rr=1.0):
    """One building in one moment."""
    H = t['Hc']
    cs = corners(b)
    pad = b['pad']; eave = b['eave']
    zbot = wall_foot(H, b, t.get('hole'))
    if b.get('roof') == 'terrace':                                                 # a house of the grammar of the prototype (DESIGN 6.12; its roofs decided by lots.terraces)
        procida.grammar_house(mesh, b, t, moment, rng, lit_p, zbot)
        return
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
    S = spec.HOUSE
    Rf = S['roof']
    ruined = (moment == 'B') and (rr < Rf['ruined']) and b['kind'] == 'house'
    if b['kind'] == 'church':
        church_shell(mesh, b, zbot, eave, col)
    elif b['kind'] == 'tower':
        tower_shell(mesh, b, zbot, eave, col)
    else:
        mesh.prism([(c[0], c[1]) for c in cs], zbot, eave, col, col, 0.8, top=False)      # walls
    ov = Rf['over']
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
                mesh.box((m[0], m[1], eave + S['parapet']['h'] / 2), (L, S['parapet']['thick'], S['parapet']['h']), math.atan2(*(bb - a)[::-1]), col)
        pg = S['pergola']
        if rng.random() < pg['p'] and b['w'] > pg['wider'] and not b.get('walk'):      # roof-terrace pergola or water tank
            p = ctr + t_ * rng.uniform(-pg['shift'], pg['shift']) + n_ * rng.uniform(-pg['shift'], pg['shift'])
            drawn_box(mesh, 'wood', (p[0], p[1], eave + 0.7), (0.9, 0.9, 1.0), ang, P['wood'])
            for su in (-0.38, 0.38):                                                          # on four legs down to the roof
                for sv in (-0.38, 0.38):
                    q = p + t_ * su + n_ * sv
                    drawn_box(mesh, 'wood', (q[0], q[1], eave + 0.1), (0.08, 0.08, 0.2), ang, tone(P['wood'], 0.7))
    elif roof in ('gable', 'hip', 'shed'):
        (wide, p_wide), (deep, p_deep), (narrow, p_narrow) = Rf['along'], Rf['across'], Rf['narrow']
        along = b.get('ridge') == 'along' or (roof == 'gable' and w_ >= d_ * wide and rng.random() < p_wide) or (roof == 'gable' and d_ > w_ * deep and rng.random() < p_deep)
        if b['kind'] == 'house' and w_ < narrow and rng.random() < p_narrow:
            along = False
        pitch = math.radians(rng.uniform(*Rf['pitch']))
        with mesh.part('roof'):
            if roof == 'hip' or b['kind'] == 'hut':
                hh = min(w_, d_) / 2 * math.tan(pitch) * Rf['hip']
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
                hz = d_ * Rf['shed']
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
                        for k in range(Rf['rafters']):
                            s_ = -L + (k + 0.5) * (2 * L / Rf['rafters'])
                            p0 = ctr + ax_ * s_ + cr * e; p1 = ctr + ax_ * s_
                            mesh.box(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, eave + hh / 2), (0.12, 0.12, 0.12), 0, P['dark'])
                with mesh.part('plaster'):
                    for sg in (-1, 1):      # gable ends in the wall colour
                        a = ctr + ax_ * L * sg - cr * half; bb = ctr + ax_ * L * sg + cr * half; r = ctr + ax_ * L * sg
                        mesh.tri((*a, eave), (*bb, eave), (*r, eave + half * math.tan(pitch)), col, 0, 0.8)
                    ch = S['chimney']
                    if rng.random() < ch['p']:      # chimney
                        p = ctr + ax_ * rng.uniform(-L * ch['along'], L * ch['along']) + cr * rng.uniform(-ch['across'], ch['across'])
                        mesh.box((p[0], p[1], eave + hh + ch['over']), (ch['side'], ch['side'], ch['h']), ang, tuple(np.array(col) * 0.85), tuple(np.array(P['dark'])))
    f = np.array(b['front'])
    sto = b['storeys']
    ground_h = (eave - pad) / sto
    W = S['window']
    shut = SHUTTER[rng.integers(0, len(SHUTTER))] if rng.random() < W['shutters'] else None
    faces = faces_of(b)
    if b['kind'] == 'church':
        church_walls(mesh, faces, moment, pad)
    else:
        door = None
        for (a, bb, nrm, dot) in faces:
            if dot > 0.7:
                door = windows(mesh, a, bb, nrm, pad, sto, rng, lit_p, True, bay=W['bay'], ground_h=ground_h, upper_h=ground_h, shutter=shut)
            elif abs(dot) < 0.3:
                windows(mesh, a, bb, nrm, pad, sto, rng, lit_p * W['side_lit'], False, bay=W['side_bay'], ground_h=ground_h, upper_h=ground_h, shutter=shut, wp=W['side'])
    if b.get('plinth'):                                                         # the stone plinth all round, and over a drop a foot of rock (DESIGN 7.13)
        plinth(mesh, H, b, zbot, door)
    for (a, bb, nrm, dot) in faces:      # floor bands and cornice on the front
        if dot > 0.7 and b['kind'] not in ('shed', 'church'):
            m = (a + bb) / 2; Lw = np.linalg.norm(bb - a); angf = math.atan2(*(bb - a)[::-1])
            lightc = tuple(np.clip(np.array(col) * 1.08 + 0.03, 0, 1))
            for s_ in range(1, sto):
                drawn_box(mesh, 'plaster', (m[0] + nrm[0] * 0.08, m[1] + nrm[1] * 0.08, pad + s_ * ground_h), (Lw + 0.02, 0.18, 0.16), angf, lightc)
            drawn_box(mesh, 'plaster', (m[0] + nrm[0] * 0.18, m[1] + nrm[1] * 0.18, eave - 0.12), (Lw + 0.3, 0.42, 0.26), angf, lightc)
    bc = S['balcony']
    if b['kind'] == 'house' and sto >= 2 and rng.random() < bc['p'] and w_ > bc['wider']:      # a balcony on the front of some houses
        a, bb, nrm, _ = max(faces, key=lambda x: x[3])
        m = (a + bb) / 2
        z = pad + ground_h + 0.05
        length = min(bc['width'], w_ - bc['margin'])
        drawn_box(mesh, 'stone', (m[0] + nrm[0] * 0.55, m[1] + nrm[1] * 0.55, z), (length, 1.0, 0.12), math.atan2(ty, tx), P['stone'])         # a slab 1 m deep
        drawn_box(mesh, 'iron', (m[0] + nrm[0] * 1.0, m[1] + nrm[1] * 1.0, z + 0.55), (length, 0.06, 1.0), math.atan2(ty, tx), tuple(np.array(P['dark']) * 1.5))   # a rail 1 m high on its edge
