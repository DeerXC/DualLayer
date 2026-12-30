"""A house as triangles: walls, a roof of one of four shapes, windows, doors, bands; the church shell and the bell tower.

The order of the draws from the generator is part of the look: a change that moves a draw moves a house.
"""
import math
import numpy as np
from shapely.geometry import LineString, MultiPoint, Point
from shapely.ops import unary_union

from .. import land, terrain as T
from ..geo import frame
from .. import spec
from ..mesh import P, plaster
from ..solids import church as CH
from .blocks import emit_block, tone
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
                mesh.doors.append((*c, *nrm))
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


def church_walls(mesh, faces, pad):
    """The church: a tall arched door and a rose window on the front, tall narrow lights on the sides."""
    frame = tuple(np.array(P['stone']) * 1.1)
    zr, rr, nr = spec.CHURCH_WINDOWS['rose']
    fr, sd = spec.CHURCH_WINDOWS['front'], spec.CHURCH_WINDOWS['side']
    for (a, bb, nrm, dot) in faces:
        m = (a + bb) / 2; u_ = (bb - a) / np.linalg.norm(bb - a); Lw = float(np.linalg.norm(bb - a))
        if dot > 0.7:
            c0 = (m[0] + nrm[0] * 0.07, m[1] + nrm[1] * 0.07, pad + zr)
            rose = lambda ang: (m[0] + nrm[0] * 0.07 + u_[0] * rr * math.cos(ang), m[1] + nrm[1] * 0.07 + u_[1] * rr * math.cos(ang), pad + zr + rr * math.sin(ang))
            with mesh.part('glass', False):
                for k in range(nr):
                    mesh.tri(c0, rose(2 * math.pi * k / nr), rose(2 * math.pi * (k + 1) / nr), P['glass'], 0.0, 0.2)
            z0, z1 = fr['z']
            for sg in (-1, 1):
                c = m + u_ * sg * fr['off']; p0 = c - u_ * fr['half'] + nrm * 0.06; p1 = c + u_ * fr['half'] + nrm * 0.06
                drawn(mesh, 'glass', (*p0, pad + z0), (*p1, pad + z0), (*p1, pad + z1), (*p0, pad + z1), P['glass'], 0.0, 0.2)
        elif abs(dot) < 0.3:
            nb = max(sd['least'], int((Lw - 1.5) / sd['every']))         # 0.75 m of wall left at each end
            z0, z1 = sd['z']
            for k in range(nb):
                c = a + u_ * (0.75 + (k + 0.5) * (Lw - 1.5) / nb); p0 = c - u_ * sd['half'] + nrm * 0.06; p1 = c + u_ * sd['half'] + nrm * 0.06
                drawn(mesh, 'stone', (*(p0 - u_ * 0.1), pad + 2.2), (*(p1 + u_ * 0.1), pad + 2.2), (*(p1 + u_ * 0.1), pad + 6.5), (*(p0 - u_ * 0.1), pad + 6.5), frame, 0, 0.3)   # its frame
                drawn(mesh, 'glass', (*p0, pad + z0), (*p1, pad + z0), (*p1, pad + z1), (*p0, pad + z1), P['glass'], 0.0, 0.2)


def church_shell(mesh, b, zbot, eave, col):
    """The walls of the church with the door in the wall that faces the square, its open leaves, and a floor: the nave is a room (the way `church_in`); its solids are
    island/solids/church.py's."""
    for bl in CH.nave_walls(zbot, b['pad'], eave):
        emit_block(mesh, bl, col)
    with mesh.part('wood'):
        for bl in CH.door_leaves(b['pad']):
            emit_block(mesh, bl, P['wood'])
    with mesh.part('paving'):
        emit_block(mesh, CH.nave_floor(b['pad']), (0.70, 0.64, 0.56))


def plinth_line(H, b, zbot, door=None, level=False):
    """The stone plinth round a house of the plan (DESIGN 7.13; the numbers in land.PLINTH), as segments of `step` m along each wall:
    (wall0, face0, wall1, face1, ground0, ground1, top0, top1, door). The face stands `out` m outside the wall, from the foot of the walls (under the lowest ground
    near the house, so it always goes into the ground: no gap) up to `height` m over the floor, and in level courses of `rise` m over that where the ground in front of it is higher: a top that
    followed the ground ran up the wall in a curve; the house
    no longer cuts the ground round it (world.on_plinth), so the plinth is what meets the ground, at whatever height the ground lies. Each wall's face is longer
    than the wall by `out` at both ends, so the faces of two walls meet at the corner. `door` (the middle of the door, xy): the segments within `door` m of it stop
    at the floor, a step in front of the door. `level`: the top lies at the floor all round (a house drawn by its art, whose doors the plan does not know)."""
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
            courses = max(0, math.ceil((hi - pad - p['slack']) / p['rise']))             # over the highest ground of the segments to each side: between two points the ground may rise higher
            pts.append((wall, face, g, pad if level else pad + h + courses * p['rise']))
        for k in range(n_):
            (w0, f0, g0, t0), (w1, f1, g1, t1) = pts[k], pts[k + 1]
            t0 = t1 = max(t0, t1)
            at_door = door is not None and np.linalg.norm((w0 + w1) / 2 - door) < p['door']
            if at_door:
                t0 = t1 = pad
            segs.append((w0, f0, w1, f1, g0, g1, t0, t1, at_door))
    return segs


def ways_walled(t):
    """The ground of the ways with the walls beside them, in plan: a foot that came through such a wall stood in the way (plinth `ways`)."""
    return unary_union([LineString(np.asarray(w['p'])[:, :2]).buffer(w['w'] / 2 + land.PLINTH['way'], cap_style='flat') for w in t['ways']])


def plinth(mesh, H, b, zbot, door=None, level=False, stone_face=True, ways=None):
    """Draws the plinth of plinth_line in dry stone: a face, the ledge from its top back to the wall and a cheek where the top steps (at the door); and where the
    ground lies more than `deep` under the floor, a foot of the same stone in front of it (`foot`). `stone_face`: False leaves the stone of the plinth to the art, the foot stays. Drawn things (not stood on): the wall behind them is solid already. `ways`: the ground
    of the ways, where no foot is drawn."""
    p = land.PLINTH
    stone = spec.PLAIN['base']['colour']
    ledge = tone(stone, p['ledge'])
    segs = plinth_line(H, b, zbot, door, level) if stone_face else ()
    plinth_courses(mesh, segs, zbot)
    tops, faces = foot(H, b, zbot)
    r = land.RUBBLE

    def clear(points):
        return ways is None or not any(ways.contains(Point(q[:2])) for q in points)
    with mesh.part('stone', False):
        core = tone(r['colours'][0], r['core'])
        stands = [clear(top) and clear(face) for top, face in zip(tops, faces)]         # a column stands whole or not at all: a top without its face hung in the air
        for k, (top, face) in enumerate(zip(tops, faces)):
            if not stands[k]:
                continue
            mesh.quad(*top, r['colours'][1], 0, 0.9)
            mesh.quad(*face, core, 0, 0.6)
            for other, inner, low, high in ((k - 1, top[0], face[0], face[3]), (k + 1, top[1], face[1], face[2])):       # its side, where the next column is left out
                if 0 <= other < len(tops) and not stands[other] and (np.allclose(tops[other][1], inner) or np.allclose(tops[other][0], inner)):
                    side = ((*inner[:2], zbot), low, high, inner)
                    mesh.quad(*side, core, 0, 0.6)
                    mesh.quad(*side[::-1], core, 0, 0.6)
        for quads, colour in rubble(H, b):
            for q in quads if clear(quads[0]) else ():
                mesh.quad(*q, colour, 0, 0.9)


def plinth_courses(mesh, segs, zbot, kept=None, stone=spec.PLAIN['base']['colour']):
    """The stones of the segments of plinth_line in dry stone, from `zbot` up: a face, the ledge from its top back to the wall, and a cheek where the top steps or, with
    `kept` (a truth value a segment), beside one that is left out."""
    ledge = tone(stone, land.PLINTH['ledge'])
    tops = [seg[6:8] if kept is None or kept[k] else (zbot, zbot) for k, seg in enumerate(segs)]
    with mesh.part('masonry', False):
        for k, (w0, f0, w1, f1, *_rest) in enumerate(segs):
            t0, t1 = tops[k]
            if max(t0, t1) > zbot:
                mesh.quad((*f0, zbot), (*f1, zbot), (*f1, t1), (*f0, t0), stone, 0, 0.7)
                mesh.quad((*f0, t0), (*f1, t1), (*w1, t1), (*w0, t0), ledge, 0, 0.7)
            nxt = (k + 1) % len(segs)
            if np.allclose(segs[nxt][0], w1) and abs(tops[nxt][0] - t1) > 1e-3:
                lo, hi = sorted((t1, tops[nxt][0]))
                mesh.quad((*w1, lo), (*f1, lo), (*f1, hi), (*w1, hi), stone, 0, 0.7)
                mesh.quad((*f1, lo), (*w1, lo), (*w1, hi), (*f1, hi), stone, 0, 0.7)


def hill_feet(mesh, t, blds, faces):
    """The stone at the foot of the houses that were cut into the hill (world.on_plinth says which are not), where the ground beside a wall lies over the floor
    inside: the plaster met the lane in a ruled line there. Up to the floor such a house has the base course of its art. A segment stands only before a
    wall that is drawn (`faces`, drawn.Faces): not over a door, an arch, a window, or where another house stands, nor in a gap between two houses narrower than `gap`,
    where a foot came up through the walked roof of the boat sheds. The top of a run is one straight line that goes with
    the ground, as the wall beside a stair does; rejected: the level courses of plinth_line, which beside a flight stood as a row of loose slabs. Returns how many stand."""
    p, H, n = land.PLINTH, t['Hc'], 0
    solid = unary_union([b['poly'] for b in blds]).buffer(p['gap'] / 2, join_style='mitre').buffer(-p['gap'] / 2, join_style='mitre')
    backs = [dict(t=tuple(a['t']), c=tuple(a['o'] + a['n'] * a['depth'] / 2 + a['t'] * (a['sides'][1] - a['sides'][0]) / 2), front=tuple(-a['n']), w=a['gap'] + sum(a['sides']), d=a['depth'],
                  pad=blds[0]['pad']) for a in t['arches'] if a['kind'] != 'wall']                        # the houses over the lanes stand on the quay as their neighbours do
    for b in [b for b in blds if not b.get('plinth') and b.get('tag') not in p['none']] + backs:
        segs = [list(seg) for seg in plinth_line(H, b, None)]
        kept = []
        for (w0, f0, w1, f1, g0, g1, *_rest) in segs:
            mid, out = (f0 + f1) / 2, (f0 - w0) + (f1 - w1)
            out = out / max(np.linalg.norm(out), 1e-9)
            meets = max(g0, g1) > b['pad'] + p['slack'] and not solid.contains(Point(mid + out * 0.05))
            for z in np.linspace(min(g0, g1) + 0.1, max(g0, g1) + p['over'], 4) if meets else ():
                met = faces.first((*(mid + out * p['before']), z), (*-out, 0.0), p['before'] + p['out'] + p['flat'])
                meets = meets and met is not None and met > p['before']
            kept.append(meets)
        k = 0
        while k < len(segs):                                                      # the runs, each along one wall
            e = k
            along = segs[k][3] - segs[k][1]
            while e < len(segs) and kept[e] and np.linalg.norm(segs[e][3] - segs[e][1] - along) < 1e-6:
                e += 1
            if 0 < e - k < p['run'] or e > k and max(max(seg[4:6]) for seg in segs[k:e]) < b['pad'] + p['least']:      # no stub of a few stones, nor a second foot before that of the art
                kept[k:e] = [False] * (e - k)
            elif e > k:
                ground = np.array([segs[k][4]] + [seg[5] for seg in segs[k:e]])
                at = np.arange(len(ground))
                line = np.polyval(np.polyfit(at, ground, 1), at)
                line += (ground - line).max() + p['over']
                for q, seg in enumerate(segs[k:e]):
                    seg[6:8] = line[q], line[q + 1]
            k = max(e, k + 1)
        if any(kept):
            n += sum(kept)
            low = min(min(seg[4], seg[5]) for seg, k in zip(segs, kept) if k)
            plinth_courses(mesh, segs, low - p['sunk'], kept, tone(P['stone'], 0.95))      # the stone of the walls of the lanes beside it
    return n


def foot(H, b, zbot):
    """The foot of stone of a house over a drop (land.PLINTH), as two lists of quads: its top, back to the plinth, and its face, one a column of `step` m. It stands
    wherever the ground lies more than `deep` under the floor, from the foot of the walls up to `deep` under the floor, `rock_out` m out at its top and leaning
    out `rock_batter` m for a metre down."""
    p = land.PLINTH
    pad, ro = b['pad'], p['rock_out']
    tops, faces = [], []
    for (a, bb, nrm, _dot) in faces_of(b):
        n_ = max(1, int(math.ceil(float(np.linalg.norm(bb - a)) / p['step'])))
        u = (bb - a) / np.linalg.norm(bb - a)
        sa, sb = a + nrm * p['out'] - u * p['out'], bb + nrm * p['out'] + u * p['out']
        col = []
        for k in range(n_ + 1):
            f = k / n_
            g = float(T.height_at(H, *(a + (bb - a) * f + nrm * ro)))
            col.append((a + (bb - a) * f, f, pad - p['deep'] if g < pad - p['deep'] else g - 0.2, sa + (sb - sa) * f))   # the rock's top: `deep` under the floor; under the ground where the drop is less

        def at(k, z, top):                                                     # the face's point of column k at height z: further out the lower it is (a batter)
            w, f, _t, _s = col[k]
            o = min(ro + p['rock_batter'] * (top - z), p['rock_max'])         # never past the reach of wall_foot: its foot stays under the ground
            return (*(w + nrm * o + u * o * (2 * f - 1)), z)
        for k in range(n_):
            (_w0, _f0, t0, s0), (_w1, _f1, t1, s1) = col[k], col[k + 1]
            if t0 < pad - p['deep'] and t1 < pad - p['deep']:                # under the ground at both ends: no drop here
                continue
            tops.append(((*s0, t0), (*s1, t1), at(k + 1, t1, t1), at(k, t0, t0)))
            faces.append((at(k, zbot, t0), at(k + 1, zbot, t1), at(k + 1, t1, t1), at(k, t0, t0)))
    return tops, faces


def foot_outlines(t, blds):
    """The ground that the feet of the houses take up in plan, one polygon a column: nothing is planted in them (parts/planting.py borders)."""
    out = []
    for b in blds:
        if b.get('plinth'):
            tops, faces = foot(t['Hc'], b, wall_foot(t['Hc'], b, t.get('hole')))
            out += [MultiPoint([p[:2] for p in top + face]).convex_hull for top, face in zip(tops, faces)]
        for u0, u1, v0, v1, _low, _high in (b.get('look') or {}).get('solids', ()):                       # and what a house of a court has before its walls
            (fx, fy), (cx, cy), h = b['front'], b['c'], b['d'] / 2
            out.append(MultiPoint([(cx + fx * (h - v) - fy * u, cy + fy * (h - v) + fx * u) for u in (u0, u1) for v in (v0, v1)]).convex_hull)
    return out


def wall_foot(H, b, hole=None):
    """The height of the foot of the walls of a building: under the lowest ground within spec.WALL_FOOT reach of its outline, and under its floor. A wall is an edge that must meet the ground on all its
    sides: a house cut into a slope stands on the high side and, on the low side, on a wall that goes down to the ground (the retaining walls of every hill town), however far that is.
    A wall that stopped short of the ground (4.8 m short, at the worst) was 5 houses of 32 and is what the author saw as a house hanging over a drop."""
    gm = T.ground_min(H, b['poly'], reach=spec.WALL_FOOT['reach'], hole=hole)
    return (b['pad'] if gm is None else min(gm, b['pad'])) - spec.WALL_FOOT['under']


def plain_roof(b):
    """Whether a building has the roof of DESIGN 6.12 (spec.PLAIN): a plain house, or a house of the quay whose roof is not walked (spec.QUAY_LOOK)."""
    return b.get('tag') in spec.ART['houses']['houses'] or spec.QUAY_LOOK.get(b.get('tag'), (None, None))[1] is not None


def roof_numbers(b):
    """The numbers of a building's roof: a plain house's or a pitched house of the quay's (plain_roof), or the others' (spec.HOUSE)."""
    if b.get('look'):
        return b['look']
    if plain_roof(b):
        return dict(spec.PLAIN['roof'], **{k: spec.HOUSE['roof'][k] for k in ('along', 'across', 'narrow')})
    return dict(spec.HOUSE['roof'], chimney=spec.HOUSE['chimney'])


def hip_rise(w, d, over, pitch, mansard=None):
    """The ridge of a hipped roof or a mansard over its eave, and the half sizes of the rectangle its upper slopes start from. Every slope of a hip rises at
    `pitch` (radians) from the eave at the overhang's edge to a ridge |w - d| / 2 each way of the middle along the longer side: its height is the half
    of the shorter side times tan(pitch). A mansard's lower slopes rise mansard['low'] at mansard['steep'] degrees first, which moves each side in by
    low / tan(steep); a hip of `pitch` stands on that smaller rectangle."""
    a, c = w / 2 + over, d / 2 + over
    low = 0.0
    if mansard:
        low = mansard['low']
        k = low / math.tan(math.radians(mansard['steep']))
        a, c = a - k, c - k
    return low + min(a, c) * math.tan(pitch), low, a, c


def roof_rise(b):
    """How high the roof of a building may stand over its eave, for the sight lines (sight.occluders): a plain house's at the steepest pitch it draws."""
    R = spec.PLAIN['roof']
    return hip_rise(b['w'], b['d'], R['over'], math.radians(R['pitch'][1]), R['mansard'] if b.get('roof') == 'mansard' else None)[0]


def hipped(mesh, b, eave, pitch, mansard, col):
    """A hipped roof or a mansard (hip_rise) over a building. Returns the ridge's axis, the axis across it, the half length of the ridge and its height."""
    t_ = np.array(b['t']); n_ = np.array([-t_[1], t_[0]]); ctr = np.array(b['c'])
    over = roof_numbers(b)['over']
    rise, low, a, c = hip_rise(b['w'], b['d'], over, pitch, mansard)
    ax, cr = (t_, n_) if a >= c else (n_, t_)
    r_len = abs(a - c)
    ridge = [ctr - ax * r_len, ctr + ax * r_len]

    def rect(hu, hv):                                                  # the four corners, anticlockwise from above (as corners())
        return [ctr - t_ * hu - n_ * hv, ctr + t_ * hu - n_ * hv, ctr + t_ * hu + n_ * hv, ctr - t_ * hu + n_ * hv]
    eaves = rect(b['w'] / 2 + over, b['d'] / 2 + over)
    foot = rect(a, c)
    if mansard:
        for i in range(4):                                             # the steep lower slopes, up to the break
            j = (i + 1) % 4
            mesh.quad((*eaves[i], eave), (*eaves[j], eave), (*foot[j], eave + low), (*foot[i], eave + low), tone(col, 0.92), 0, 0.9)
    for i in range(4):
        j = (i + 1) % 4
        ri = min(ridge, key=lambda r: np.linalg.norm(foot[i] - r)); rj = min(ridge, key=lambda r: np.linalg.norm(foot[j] - r))
        if ri is rj:                                                   # a hipped end
            mesh.tri((*foot[i], eave + low), (*foot[j], eave + low), (*ri, eave + rise), col, 0, 0.9)
        else:                                                          # a long side, up to the whole ridge
            mesh.quad((*foot[i], eave + low), (*foot[j], eave + low), (*rj, eave + rise), (*ri, eave + rise), col, 0, 0.9)
    return ax, cr, r_len, eave + rise


def court_solid(mesh, b, zbot):
    """The solid of a house of a court, by its numbers (directions.py HOUSE): the walls from their foot to the eave, the slopes of its roof, its chimney and
    its boxes. Nothing of it is seen: art/courts draws the house."""
    n, z0, top = b['look'], b['pad'], b['eave'] + b['rise']
    front = np.array(b['front']); along = np.array([-front[1], front[0]])
    ang = math.atan2(along[1], along[0])
    origin = np.array(b['c']) + front * b['d'] / 2
    w, d, o, eave = b['w'], b['d'], n['over'], b['eave']
    grey = tuple(P['stone'])

    def at(u, v, z):
        return (*(origin + along * u - front * v), z)

    def box(u0, u1, v0, v1, low, high):
        mesh.box(at((u0 + u1) / 2, (v0 + v1) / 2, (low + high) / 2), (u1 - u0, v1 - v0, high - low), ang, grey)
    with mesh.part('plaster'):
        mesh.prism([(c[0], c[1]) for c in corners(b)], zbot, eave, grey, grey, 0.8, top=n['roof'] == 'flat')
        if n['roof'] == 'flat':
            for u0, u1, v0, v1 in ((-w / 2, w / 2, 0.0, 0.2), (-w / 2, w / 2, d - 0.2, d), (-w / 2, 0.2 - w / 2, 0.0, d), (w / 2 - 0.2, w / 2, 0.0, d)):
                box(u0, u1, v0, v1, eave, top)
        if n['chimney']:
            c, s = n['chimney'], n['chimney']['side'] / 2
            box(c['u'] - s, c['u'] + s, c['v'] - s, c['v'] + s, eave, top + c['up'])
    a, c, f, k = -w / 2 - o, w / 2 + o, -o, d + o                             # the edge of the overhang: a, c along the front, f, k from the front to the back
    rect = [(a, f), (c, f), (c, k), (a, k)]
    if n['roof'] == 'lean':
        side = ('front', 'end1', 'back', 'end0').index(n['low'])               # the edge of `rect` from its corner of this number is the low one
        heights = [eave if i in (side, (side + 1) % 4) else top for i in range(4)]
        slopes = [[(*p, z) for p, z in zip(rect, heights)]]
    elif n['roof'] == 'flat':
        slopes = []
    else:
        half = abs(w - d) / 2 if n['roof'] == 'hip' else (w if n['along'] else d) / 2 + o              # half the length of the ridge
        r0, r1 = ((-half, d / 2, top), (half, d / 2, top)) if n['along'] else ((0.0, d / 2 - half, top), (0.0, d / 2 + half, top))
        p = [(*q, eave) for q in rect]
        slopes = [[p[0], p[1], r1, r0], [p[2], p[3], r0, r1], [p[1], p[2], r1], [p[3], p[0], r0]] if n['along'] else \
            [[p[1], p[2], r1, r0], [p[3], p[0], r0, r1], [p[0], p[1], r0], [p[2], p[3], r1]]
    with mesh.part('roof'):
        for s in slopes:                                                       # (a gable's two last triangles stand upright: its ends)
            q = [at(*v) for v in s]
            for i in range(1, len(q) - 1):
                mesh.tri(q[0], q[i], q[i + 1], grey, 0, 0.9)
    with mesh.part('stone'):
        for u0, u1, v0, v1, low, high in n['solids']:
            box(u0, u1, v0, v1, z0 + low, z0 + high)
    mesh.doors.append((*at(n['door'], 0.0, z0)[:2], *front))


def court_lights(blds):
    """The lights of the houses of the courts (directions.py `lights`) as the town file has them: (x, y, z, range, intensity, flicker, the nights it is dark)."""
    out = []
    for b in blds:
        for u, v, z, reach, strength in (b.get('look') or {}).get('lights', ()):
            (fx, fy), (cx, cy), w = b['front'], b['c'], b['d'] / 2 - v            # `front` looks out of the house, u runs along (-front y, front x) as in court_solid
            out.append((cx + fx * w - fy * u, cy + fy * w + fx * u, b['pad'] + z, reach, strength, 0.04, ('storm',)))
    return out


def house(mesh, b, t, rng):
    """One building."""
    H = t['Hc']
    lit_p = spec.HOUSE['window']['lit']
    cs = corners(b)
    pad = b['pad']; eave = b['eave']
    zbot = wall_foot(H, b, t.get('hole'))
    if b.get('look'):                                                              # a house of a court (directions.py): its art draws it
        court_solid(mesh, b, zbot)
        return
    if b.get('roof') == 'terrace':                                                 # a house of the grammar of the prototype (DESIGN 6.12; its roofs decided by lots.terraces)
        procida.grammar_house(mesh, b, t, rng, lit_p, zbot)
        return
    idx = rng.integers(0, len(PLASTER)); rng.uniform(0, 1)       # WHY: the draw after the colour stays, so that a house keeps its shape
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
    Rf = roof_numbers(b)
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
    elif roof in ('gable', 'hip', 'mansard'):
        (wide, p_wide), (deep, p_deep), (narrow, p_narrow) = S['roof']['along'], S['roof']['across'], S['roof']['narrow']
        along = b.get('ridge') == 'along' or (roof == 'gable' and w_ >= d_ * wide and rng.random() < p_wide) or (roof == 'gable' and d_ > w_ * deep and rng.random() < p_deep)
        if b['kind'] == 'house' and w_ < narrow and rng.random() < p_narrow:
            along = False
        pitch = math.radians(rng.uniform(*Rf['pitch']))
        if roof == 'gable':
            ax_, cr, half, L = (t_, n_, d_ / 2, w_ / 2) if along else (n_, t_, w_ / 2, d_ / 2)
            hh = (half + ov) * math.tan(pitch)
            e = half + ov
            A0 = ctr - ax_ * (L + ov) - cr * e; A1 = ctr + ax_ * (L + ov) - cr * e
            B0 = ctr - ax_ * (L + ov) + cr * e; B1 = ctr + ax_ * (L + ov) + cr * e
            R0 = ctr - ax_ * (L + ov); R1 = ctr + ax_ * (L + ov)
            with mesh.part('roof'):
                mesh.quad((*A0, eave), (*A1, eave), (*R1, eave + hh), (*R0, eave + hh), rcol, 0, 0.9)
                mesh.quad((*B1, eave), (*B0, eave), (*R0, eave + hh), (*R1, eave + hh), tuple(np.array(rcol) * 0.97), 0, 0.9)
            with mesh.part('plaster'):
                for sg in (-1, 1):      # gable ends in the wall colour
                    a = ctr + ax_ * L * sg - cr * half; bb = ctr + ax_ * L * sg + cr * half; r = ctr + ax_ * L * sg
                    mesh.tri((*a, eave), (*bb, eave), (*r, eave + half * math.tan(pitch)), col, 0, 0.8)
            top = eave + hh
        else:
            with mesh.part('roof'):
                ax_, cr, L, top = hipped(mesh, b, eave, pitch, Rf.get('mansard') if roof == 'mansard' else None, rcol)
        ch = Rf['chimney']
        if rng.random() < ch['p']:      # a chimney on the ridge
            p = ctr + ax_ * rng.uniform(-L * ch['along'], L * ch['along']) + cr * rng.uniform(-ch['across'], ch['across'])
            with mesh.part('plaster'):
                mesh.box((p[0], p[1], top + ch['over']), (ch['side'], ch['side'], ch['h']), ang, tuple(np.array(col) * 0.85), tuple(np.array(P['dark'])))
    sto = b['storeys']
    ground_h = (eave - pad) / sto
    W = S['window']
    shut = SHUTTER[rng.integers(0, len(SHUTTER))] if rng.random() < W['shutters'] else None
    faces = faces_of(b)
    if b['kind'] == 'church':
        church_walls(mesh, faces, pad)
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
