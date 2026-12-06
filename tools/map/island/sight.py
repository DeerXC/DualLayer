"""Sight lines on the model: rays from eye height over the ground and the buildings, to the landmarks."""
import numpy as np
from shapely import contains_xy

from . import terrain as T, spec

ROOF_RISE = {'gable': 2.4, 'hip': 2.0, 'shed': 1.2, 'flat': 0.7, 'spire': 8.0}
EYE = 1.65


def occluders(t, blds):
    """A height field of everything that blocks the view: ground, buildings (eave and roof), the lighthouse."""
    H = t['Hc']
    top = H.copy()
    for b in blds:
        win = T.window(b['poly'].bounds)
        m = contains_xy(b['poly'], T.GX[win], T.GY[win])
        roof = 0.1 if b['kind'] == 'shed' else 8.0 if b['kind'] == 'tower' else ROOF_RISE.get(b.get('roof'), 1.0)
        roof = b.get('rise', roof)                                                    # a terrace knows its own rise (lots.terraces)
        top[win] = np.where(m, np.maximum(top[win], b['eave'] + roof), top[win])
    lx, ly = spec.LIGHTHOUSE
    m = ((T.GX - lx) ** 2 + (T.GY - ly) ** 2) < 3.2 ** 2
    return np.where(m, np.maximum(top, spec.LIGHT['floor'] + 18.5), top)


def visible(top, a, b, stop=3.2, step=0.5, clear=0.3):
    """Is b (a point, or any of a list of points) seen from a? A ray is blocked where the occluders rise above it."""
    if isinstance(b, list):
        return any(visible(top, a, q, stop, step, clear) for q in b)
    a = np.array(a, float); b = np.array(b, float)
    d = b - a
    n = int(float(np.hypot(d[0], d[1])) / step)
    if n < 2:
        return True
    s = np.arange(1, n) / n
    x = a[0] + d[0] * s; y = a[1] + d[1] * s; z = a[2] + d[2] * s
    near = np.hypot(x - b[0], y - b[1]) < stop          # the last stretch before the target does not count
    ix = ((x - T.X0) / T.RES).astype(int); iy = ((y - T.Y0) / T.RES).astype(int)
    inside = ~near & (ix >= 0) & (ix < T.NX) & (iy >= 0) & (iy < T.NY)
    return not bool((top[iy[inside], ix[inside]] > z[inside] - clear).any())


def landmarks(t):
    lx, ly = spec.LIGHTHOUSE
    bx, by = spec.BELL_TOWER
    hx, hy = spec.HALL['c']
    return {'lighthouse': (lx, ly, spec.LIGHT_TOP + 4.0),
            'bell tower': (bx, by, spec.CHURCH_Z + 16.5),
            'harbour': [(14.0, -30.0, 0.5), (30.0, -33.0, 0.5), (0.0, -33.0, 0.5), (-14.0, -33.0, 0.5)],
            'heap (B)': (sum((spec.HEAP['x0'], spec.HEAP['x1'])) / 2, -22.0, 3.0),
            'wreck mast (B)': (*spec.WRECK_XY, 9.5),
            'market hall clock': (hx, hy, spec.SQUARE_Z + 10.0)}


def run(t, blds):
    """The first frame, each overlook, and how much of the net sees a tower."""
    top = occluders(t, blds)
    lm = landmarks(t)
    out = {'first': {k: visible(top, spec.FIRST_FRAME, v) for k, v in lm.items()}, 'overlooks': {}}
    for id_, o in t['overlooks'].items():
        e = (o['xy'][0], o['xy'][1], o['z'] + 1.15)
        out['overlooks'][id_] = (o['text'], {k: visible(top, e, v) for k, v in lm.items() if k not in ('heap (B)', 'wreck mast (B)')})
    seen = tot = 0
    for w in t['ways']:
        if w.get('underground'):
            continue
        for i in range(0, len(w['p']), 8):
            e = (w['p'][i][0], w['p'][i][1], w['z'][i] + EYE)
            tot += 1
            seen += visible(top, e, lm['lighthouse']) or visible(top, e, lm['bell tower'])
    out['coverage'] = (seen, tot)
    return out


def blind_stretches(t, blds, skip=('cliffstair_w', 'eastshore'), step=8):
    """Longest run (m) of each street without a tower in view, sampled every step points (4 m). DESIGN 7.10: no more than 25 m."""
    top = occluders(t, blds); lm = landmarks(t)
    out = {}
    for w in t['ways']:
        if w.get('underground') or w['id'] in skip or w['kind'] not in ('street', 'ramp'):
            continue
        run_ = best = 0
        for i in range(0, len(w['p']), step):
            e = (w['p'][i][0], w['p'][i][1], w['z'][i] + EYE)
            if visible(top, e, lm['lighthouse']) or visible(top, e, lm['bell tower']):
                run_ = 0
            else:
                run_ += 1; best = max(best, run_)
        out[w['id']] = best * step * 0.5
    return out


def _candidates(t, o, by):
    """(xy, z) places along the stretch of way or line an overlook may take."""
    src = o['src']
    if o['mode'] == 'quayline':
        return [(np.array([x, T.quay_face(x) + src['dy']]), src['z']) for x in np.arange(src['x0'], src['x1'], 0.5)]
    if o['mode'] == 'line':
        return [(np.array([x, src['y']]), T.height_at(t['Hc'], x, src['y'])) for x in np.arange(src['x0'], src['x1'], 0.5)]
    w = by[src]
    f0, f1 = o.get('frac', (0.0, 1.0))
    return [(w['p'][i], float(w['z'][i])) for i in range(int(f0 * (len(w['p']) - 1)), int(f1 * (len(w['p']) - 1)) + 1)]


def place_overlooks(t, blds):
    """Each overlook is put where the model sees most of what it must show: sight lines decide the place."""
    top = occluders(t, blds); lm = landmarks(t); by = {w['id']: w for w in t['ways']}
    res = {}
    for o in spec.OVERLOOKS:
        cands = _candidates(t, o, by)
        along_line = o['mode'] in ('line', 'quayline')
        best = None
        for k, (xy, z) in enumerate(cands):
            e = (xy[0], xy[1], z + 1.15)
            vis = [m for m in o['must'] if visible(top, e, lm[m])]
            edge = min(k, len(cands) - 1 - k)      # a place to sit is a little way from the end of a stretch
            score = len(vis) * 10 + (min(edge, 6) * 0.1 if along_line else 0) + (k * 0.001 if o['id'] in ('o6', 'o4') else 0)
            if best is None or score > best[0]:
                best = (score, xy, z, vis)
        _, xy, z, vis = best
        f = np.array(o['face'], float) / np.linalg.norm(o['face'])
        res[o['id']] = dict(xy=np.array(xy), z=z, face=tuple(f), must=o['must'], seen=vis, text=o['text'])
    t['overlooks'] = res
    return res
