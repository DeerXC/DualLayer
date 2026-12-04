"""Named preview pictures of the island, drawn by the software renderer (render.py)."""
import math
import re
import time

import numpy as np
from PIL import Image

from island import ground as G, spec, world
from . import render

SUN = {'A': (-0.85, -0.38, 0.42), 'B': (-0.40, 0.30, 0.86)}      # the direction to the light
EYE_STAND = 1.65
_scenes = {}


def get_scene(t, blds, moment):
    """The rendered scene of one moment, with its shadow map (kept for the next picture)."""
    if moment not in _scenes:
        sh = world.shared(t, blds)
        cols, role, kcell = G.colours(t, sh.paved, sh.stairm)
        V, C, _R, K, _cell = G.triangles(t, cols, role, kcell)
        zero = np.zeros(len(V), np.float32)
        ov = world.objects(t, blds, moment, sh)
        arrs = [np.concatenate([a, b]) for a, b in zip((V, C, zero, K, zero), ov[:5])]
        r = render.Scene(*arrs, n_terr=len(V))
        r.shadow_map(SUN[moment], 4096)
        _scenes[moment] = r
    return _scenes[moment]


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
    'quayB': ('B', (22.0, -24.8, 2.65), 280, 6, 70), 'quayA': ('A', (22.0, -24.8, 2.65), 280, 6, 70),
    'squareA': ('A', (22.0, -7.2, spec.SQUARE_Z + EYE_STAND), 285, 2, 70), 'seaviewA': ('A', (7.0, -8.0, spec.SQUARE_Z + EYE_STAND), 175, -4, 72),
    'shedroofA': ('A', (28.0, -16.5, spec.SHEDROOF_Z + EYE_STAND), 170, -6, 76), 'churchA': ('A', (-28.5, 4.0, spec.CHURCH_Z + EYE_STAND), 270, 8, 72),
    'cornerA': ('A', (-4.9, -24.0, 2.6), 0, 22, 72), 'cornerB': ('B', (-4.9, -25.0, 2.6), 0, 20, 72), 'cornerInB': ('B', (-4.9, -17.5, 4.5), 20, -4, 80),
    'shedsA': ('A', (21.0, -23.5, 2.6), 60, 14, 74), 'shedsB': ('B', (31.0, -26.0, 2.6), 20, 18, 74), 'roofsA': ('A', (21.0, -13.5, 8.9), 80, -4, 76),
    'moleA': ('A', (9.3, -39.0, 2.6), 180, 6, 74), 'moleB': ('B', (30.0, -44.0, 3.9), 300, 6, 76), 'hallA': ('A', (15.0, -13.0, 8.3 + 1.65), 0, 10, 72),
    'loggiaA': ('A', (15.0, 0.5, 16.0 + 1.65), 180, -8, 80), 'orchardA': ('A', (40.0, -11.5, 6.1 + 1.65), 0, 8, 76), 'marketB': ('B', (0.0, -9.3, 7.6 + 1.65), 8, 14, 74),
    'loftA': ('A', (25.5, -17.0, 5.3 + 1.65), 0, 0, 80),
}
AERIAL = {'aerialA': ('A', (30, -150, 80), (0, 6, 14), 36, 0.0012), 'aerialB': ('B', (30, -150, 80), (0, 6, 14), 36, 0.0022),
          'aerialNW': ('A', (-120, 90, 85), (0, 6, 14), 40, 0.0012)}
NAMES = list(FIXED) + ['stairA', 'laneA', 'revealA', 'revealB', 'northB'] + list(AERIAL) + ['ovo1A .. ovo6B (an overlook: ov<id><A|B>)']


def view_of(name, t):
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


def shot(t, blds, name, path, small=False):
    """Render one named picture to path; returns the seconds it took."""
    mo, eye, tgt, fov, fog = view_of(name, t)
    W, H, ss = (800, 450, 1) if small else (1600, 900, 2)
    sc = get_scene(t, blds, mo)
    t0 = time.time()
    img = render.render(sc, render.look_at(eye, tgt), mo, W, H, ss, fov, SUN[mo], fog=fog, rain=(mo == 'B'), hgrid=t['Hc'])
    Image.fromarray((img * 255).astype(np.uint8)).save(path)
    return time.time() - t0
