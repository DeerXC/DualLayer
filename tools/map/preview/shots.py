"""Named preview pictures of the island, drawn by the software renderer (render.py)."""
import math
import re
import time

import numpy as np
from PIL import Image

from island import ground as G, land as L, mesh as M, palette as P, spec, terrain as T, world
from island.parts import church, lighthouse, looks, q1, q2, q4, underground
from town.materials import THING_COLOURS, Materials
from . import render

SUN = {'A': (-0.85, -0.38, 0.42), 'B': (-0.40, 0.30, 0.86)}      # the direction to the light
EYE_STAND = 1.65
_scenes = {}


def thing_triangles(t, blds, moment, state):
    """The things (src/scene/Things.h) in `state` (0 shut, 1 done) in one moment, as arrays like Mesh.arrays: as the game draws them, a box as its look (island/parts/looks.py)
    when it has one, else as a cube."""
    m = M.Mesh()
    for th in q1.things(world.wall_faces(blds, world.shared(t, blds).plan), t['finds']) + q2.stall_things(t) + church.church_things(t, blds) + q4.child_things(t, blds) + lighthouse.keeper_things(blds)[0]:
        for st, mm, mat, c, half, *rest in th['boxes']:
            if st != state or moment not in mm:
                continue
            yaw = rest[:1]
            if len(rest) > 1 and rest[1]:
                look_parts(m, c, half, rest[0], rest[1])
                continue
            a, b, *shines = THING_COLOURS[mat]
            col = tuple(Materials.pair(a, b, bool(shines))[0 if moment == 'A' else 1])
            m.box(c, (2 * half[0], 2 * half[1], 2 * half[2]), yaw[0] if yaw else 0.0, col)
    return m.arrays()


def look_parts(m, c, half, yaw, name):
    """The parts of the look `name` of a box at c turned by yaw, into the mesh m (the same placing as src/scene/Things.h Part)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    for shape, (u, v, w), (su, sv, sw), pyaw, tilt, col, _glow in looks.LOOKS[name](half):
        at = (c[0] + u * ca - v * sa, c[1] + u * sa + v * ca, c[2] + w)
        if shape == looks.CYLINDER and not tilt:
            m.cyl(at[:2], su / 2, su / 2, at[2] - sw / 2, at[2] + sw / 2, col, n=12)
        elif shape == looks.CYLINDER:                                   # its axis, w, turned round u toward +v as the game turns it (RotationX), then round w by the yaw
            cy, sy = math.cos(yaw + pyaw), math.sin(yaw + pyaw)
            av, aw = math.sin(tilt) * sw / 2, math.cos(tilt) * sw / 2
            d = (-av * sy, av * cy, aw)
            m.tube(tuple(a - b for a, b in zip(at, d)), tuple(a + b for a, b in zip(at, d)), su / 2, su / 2, col, n=12)
        else:                                                           # mesh.box turns up toward -v for a positive tilt: the game's sign is the other
            m.box(at, (su, sv, sw), yaw + pyaw, col, tilt=(0.0, -tilt) if tilt else None)


def ground_colours(t, cell):
    """The colour in A of each triangle of the ground, from the kind of the map (ground.kinds) at the middle of its cell: the game draws the kinds in its shader with
    brush edges; the preview takes one colour a cell."""
    names = L.GROUND['kinds']
    rgb = np.array([[int(P.GROUND[n][i:i + 2], 16) / 255.0 for i in (1, 3, 5)] for n in names], np.float32)
    kinds = G.kinds(t)
    iy, ix = np.divmod(cell, T.NX)
    s = L.GROUND['texel']
    ky = np.clip(((iy + 0.5) * T.RES / s).astype(int), 0, kinds.shape[0] - 1); kx = np.clip(((ix + 0.5) * T.RES / s).astype(int), 0, kinds.shape[1] - 1)
    return rgb[kinds[ky, kx]]


def get_scene(t, blds, moment, state=None):
    """The rendered scene in the light of one moment, with its shadow map (kept for the next picture). `state`: the state of the things drawn (None: not drawn)."""
    key = (moment, state)
    if key not in _scenes:
        sh = world.shared(t, blds)
        V, cell = G.triangles(t)
        C = ground_colours(t, cell)
        K = np.ones(len(V), np.float32)
        zero = np.zeros(len(V), np.float32)
        ov = world.objects(t, blds, sh)
        parts = [ov[:5]] + ([thing_triangles(t, blds, moment, state)[:5]] if state is not None else [])
        arrs = [np.concatenate([(V, C, zero, K, zero)[k]] + [p[k] for p in parts]) for k in range(5)]
        r = render.Scene(*arrs, n_terr=len(V))
        r.shadow_map(SUN[moment], 4096)
        _scenes[key] = r
    return _scenes[key]


def look(eye, az_deg, pitch_deg, dist=60):
    """A point dist metres from the eye along a compass bearing (0 = +y) and a pitch."""
    a = math.radians(az_deg); p = math.radians(pitch_deg)
    return (eye[0] + dist * math.sin(a) * math.cos(p), eye[1] + dist * math.cos(a) * math.cos(p), eye[2] + dist * math.sin(p))


def on_way(t, wid, f, h=EYE_STAND, ahead=0.12):
    """(eye, target) a fraction f along a way, looking ahead along it."""
    w = {w['id']: w for w in t['ways']}[wid]; n = len(w['p'])
    i = int(f * (n - 1)); j = min(n - 1, i + max(2, int(ahead * n)))
    return (w['p'][i][0], w['p'][i][1], w['z'][i] + h), (w['p'][j][0], w['p'][j][1], w['z'][j] + h + 0.3)


FIXED = {      # name: (moment, eye, bearing, pitch, lens)
    'firstB': ('B', spec.FIRST_FRAME, 308, 20.6, 78), 'firstA': ('A', spec.FIRST_FRAME, 308, 20.6, 78),
    'lookcrateA': ('A', (9.6, -22.9, 2.4), 320, -14, 60), 'lookdeskA': ('A', (1.3, -18.5, 2.5), 323, -21, 60), 'lookpierA': ('A', (9.2, -38.7, 2.3), 180, -24, 60),   # the looks of things (+0)
    'quayB': ('B', (22.0, -24.8, 2.65), 280, 6, 70), 'quayA': ('A', (22.0, -24.8, 2.65), 280, 6, 70),
    'squareA': ('A', (22.0, -7.2, spec.SQUARE_Z + EYE_STAND), 285, 2, 70), 'seaviewA': ('A', (7.0, -8.0, spec.SQUARE_Z + EYE_STAND), 175, -4, 72),
    'shedroofA': ('A', (28.0, -16.5, spec.SHEDROOF_Z + EYE_STAND), 170, -6, 76), 'churchA': ('A', (-28.5, 4.0, spec.CHURCH_Z + EYE_STAND), 270, 8, 72),
    'cornerA': ('A', (-4.9, -24.0, 2.6), 0, 22, 72), 'cornerB': ('B', (-4.9, -25.0, 2.6), 0, 20, 72), 'cornerInB': ('B', (-4.9, -17.5, 4.5), 20, -4, 80),
    'shedsA': ('A', (21.0, -23.5, 2.6), 60, 14, 74), 'shedsB': ('B', (31.0, -26.0, 2.6), 20, 18, 74), 'roofsA': ('A', (21.0, -13.5, 8.9), 80, -4, 76),
    'moleA': ('A', (9.3, -39.0, 2.6), 180, 6, 74), 'moleB': ('B', (30.0, -44.0, 3.9), 300, 6, 76), 'hallA': ('A', (15.0, -13.0, 8.3 + 1.65), 0, 10, 72),
    'loggiaA': ('A', (15.0, 0.5, 16.0 + 1.65), 180, -8, 80), 'orchardA': ('A', (40.0, -11.5, 6.1 + 1.65), 0, 8, 76), 'marketB': ('B', (0.0, -9.3, 7.6 + 1.65), 8, 14, 74),
    'loftA': ('A', (25.5, -17.0, 5.3 + 1.65), 0, 0, 80),
    'mouthB': ('B', (-61.0, -11.6, 3.9), 306, -20, 74), 'mouthA': ('A', (-61.0, -11.6, 3.9), 306, -20, 74),
    'squareA': ('A', (-28.5, 0.5, 24.6 + 1.65), 275, 6, 74), 'squareB': ('B', (-28.5, 0.5, 24.6 + 1.65), 275, 6, 74),
    'towerInA': ('A', (-35.5, 8.6, 24.6 + 1.65), 270, 6, 80), 'stairInA': ('A', (-35.4, 11.0, 24.6 + 1.3 * 3 + 1.65), 180, 6, 80),
    'belfryA': ('A', (-37.4, 8.4, 37.6 + 1.65), 120, 0, 84), 'porchRoofA': ('A', (-37.2, 3.4, 28.2 + 1.65), 0, 2, 78),
    'lightDoorA': ('A', (1.6, 14.0, spec.LIGHT['floor'] + 1.65), 270, 4, 78), 'lightInA': ('A', (-1.2, 12.0, spec.LIGHT['floor'] + 1.65), 200, 8, 84),
    'lampB': ('B', (-5.0, 15.5, spec.LIGHT_TOP + 1.65), 90, -6, 84), 'galleryA': ('A', (-0.6, 14.0, spec.LIGHT_TOP + 1.65), 0, -10, 84),
    'summitA': ('A', (13.0, 24.0, 40.0), 225, -14, 60), 'cottageInA': ('A', (5.5, 10.2, spec.COTTAGE_PAD + 1.65), 180, 4, 84), 'cottageB': ('B', (5.5, 10.2, spec.COTTAGE_PAD + 1.65), 180, 4, 84),
    'cellarA': ('A', (-40.0, 15.6, 23.4 + 1.65), 0, -4, 76), 'cellarB': ('B', (-40.0, 15.6, 23.4 + 1.65), 0, -4, 76),
    'fisherA': ('A', (9.0, -38.8, 1.0 + 1.5), 200, 2, 56), 'wellA': ('A', (-2.0, 28.5, 21.0 + 1.6), 20, 2, 58), 'keeperA': ('A', (11.0, -7.3, 8.3 + 1.6), 0, 2, 56),
    'seastairA': ('A', (15.0, -24.5, 1.0 + 1.65), 0, 14, 70), 'seastairB': ('B', (15.0, -24.5, 1.0 + 1.65), 0, 14, 70), 'westA': ('A', (-9.0, -23.0, 1.0 + 1.65), 120, 6, 70), 'northA': ('A', (-30.0, 20.0, 24.6 + 8.0), 100, -22, 60),
    'shrineB': ('B', (7.3, 4.4, 16.5 + 1.6), 40, 2, 70), 'stallstairB': ('B', (26.0, 5.2, 16.7 + 1.6), 150, 6, 70),
    'img1_0': ('B', (7.3, 4.4, 16.5 + 0.9), 0, 2, 70), 'img2_0': ('B', (26.0, 5.2, 16.7 + 0.9), 0, 4, 70),
    'img1_90': ('B', (7.3, 4.4, 16.5 + 0.9), 90, 2, 70), 'img2_90': ('B', (26.0, 5.2, 16.7 + 0.9), 90, 4, 70),
    'img1_180': ('B', (7.3, 4.4, 16.5 + 0.9), 180, 2, 70), 'img2_180': ('B', (26.0, 5.2, 16.7 + 0.9), 180, 4, 70),
    'img1_270': ('B', (7.3, 4.4, 16.5 + 0.9), 270, 2, 70), 'img2_270': ('B', (26.0, 5.2, 16.7 + 0.9), 270, 4, 70),
    'down2a': ('B', (26.0, 5.2, 16.7 + 1.6), 200, -28, 62), 'down2b': ('B', (26.0, 5.2, 16.7 + 1.6), 160, -28, 62), 'down2c': ('B', (26.0, 5.2, 16.7 + 1.6), 240, -28, 62), 'down2d': ('B', (26.0, 5.2, 16.7 + 1.6), 120, -28, 62),
    'stallA': ('A', (25.5, -7.8, 8.3 + 1.65), 10, 8, 74), 'stallB': ('B', (25.5, -7.8, 8.3 + 1.65), 10, 8, 74),
}
AERIAL = {'aerialA': ('A', (30, -150, 80), (0, 6, 14), 36, 0.0012), 'aerialB': ('B', (30, -150, 80), (0, 6, 14), 36, 0.0022),
          'aerialNW': ('A', (-120, 90, 85), (0, 6, 14), 40, 0.0012)}
NAMES = list(FIXED) + ['look@NAME[@B]+0 (in front of a thing of the town file)', 'stairA', 'laneA', 'revealA', 'revealB', 'northB'] + list(AERIAL) + ['ovo1A .. ovo6B (an overlook: ov<id><A|B>)']


def view_of(name, t):
    m = re.fullmatch(r'tunnel([AB])@([0-9.]+)', name)        # inside the tunnel under the headland, a fraction of the way up it, looking up it
    if m:
        p, z = underground.line(t)
        i = int(float(m.group(2)) * (len(p) - 1)); j = min(len(p) - 1, i + 8)
        return m.group(1), (p[i][0], p[i][1], z[i] + 1.6), (p[j][0], p[j][1], z[j] + 1.6), 76, None
    """(moment, eye, target, lens, fog) of a named picture."""
    m = re.fullmatch(r'ov(o[1-6])([AB]?)', name)      # an overlook, as seen from its bench
    if m:
        o = t['overlooks'][m.group(1)]
        f = np.array(o['face']); eye = (o['xy'][0], o['xy'][1], o['z'] + 1.5)
        return (m.group(2) or 'A'), eye, look(eye, math.degrees(math.atan2(f[0], f[1])), -3), 76, None
    if name in FIXED:
        mo, eye, az, pit, fov = FIXED[name]
        return mo, eye, look(eye, az, pit), fov, None
    if name == 'stairA':
        return 'A', (15, -23.0, 2.7), (15, -9, 9.8), 66, None
    if name == 'laneA':
        e, g = on_way(t, 'lowlane', 0.12, ahead=0.15); return 'A', e, g, 70, None
    if name in ('revealA', 'revealB'):
        e, _ = on_way(t, 'lighthouseroad', 0.36); return name[-1], e, look(e, 170, -6), 78, None
    if name == 'northB':
        e, _ = on_way(t, 'cliffpath_n', 0.9); return 'B', e, look(e, 5, -3), 74, None
    if name in AERIAL:
        return AERIAL[name]
    raise KeyError(name)


def look_at_thing(t, blds, spec_):
    """(moment, eye, target, lens, fog) of 'look@NAME' or 'look@NAME@B': in front of the first box of the thing NAME in that moment (A unless named), 1.6 m back from it on the side
    of its handle (where the body stands to use it), a little over it, looking at it."""
    parts = spec_.split('@')
    name, mo = parts[1], (parts[2] if len(parts) > 2 else 'A')
    walls = world.wall_faces(blds, world.shared(t, blds).plan)
    things = q1.things(walls, t['finds']) + q2.stall_things(t) + church.church_things(t, blds) + q4.child_things(t, blds) + lighthouse.keeper_things(blds)[0]
    th = next(x for x in things if x['name'] == name)
    c = next(b[3] for b in th['boxes'] if mo in b[1])
    h = th['handle']
    d = np.array([h[0] - c[0], h[1] - c[1]])
    d = d / np.linalg.norm(d) if np.linalg.norm(d) > 0.2 else np.array([0.0, -1.0])
    eye = (c[0] + d[0] * 1.6, c[1] + d[1] * 1.6, c[2] + 0.7)
    return mo, eye, (c[0], c[1], c[2]), 60, None


def shot(t, blds, name, path, small=False):
    """Render one named picture to path; returns the seconds it took."""
    state = int(name[-1]) if name[-2:-1] == '+' else None          # 'stallB+1': the things in their state 1 (done)
    if name.startswith('look@'):
        mo, eye, tgt, fov, fog = look_at_thing(t, blds, name.split('+')[0])
    else:
        mo, eye, tgt, fov, fog = view_of(name.split('+')[0] if not name.startswith('tunnel') else name, t)
    W, H, ss = (800, 450, 1) if small else (1600, 900, 2)
    sc = get_scene(t, blds, mo, state)
    t0 = time.time()
    img = render.render(sc, render.look_at(eye, tgt), mo, W, H, ss, fov, SUN[mo], fog=fog, rain=(mo == 'B'), hgrid=t['Hc'])
    Image.fromarray((img * 255).astype(np.uint8)).save(path)
    return time.time() - t0
