"""Sight lines on the model: rays from eye height over the ground and the buildings, to the landmarks."""
import numpy as np
from shapely import contains_xy

from . import terrain as T, spec
from .parts.houses import plain_roof, roof_rise

ROOF_RISE = {'gable': 2.4, 'hip': 2.0, 'shed': 1.2, 'flat': 0.7, 'spire': 8.0}
EYE = 1.65


def occluders(t, blds):
    """A height field of everything that blocks the view: ground, buildings (eave and roof), the crowns of the plants (none before they are planted), the lighthouse."""
    H = t['Hc']
    top = H.copy()
    for b in blds:
        win = T.window(b['poly'].bounds)
        m = contains_xy(b['poly'], T.GX[win], T.GY[win])
        roof = 0.1 if b['kind'] == 'shed' else 8.0 if b['kind'] == 'tower' else ROOF_RISE.get(b.get('roof'), 1.0)
        roof = b.get('rise', roof)                                                    # a terrace knows its own rise (lots.terraces)
        if plain_roof(b):                                                             # its pitched roof (DESIGN 6.12)
            roof = roof_rise(b)
        top[win] = np.where(m, np.maximum(top[win], b['eave'] + roof), top[win])
    for p in t.get('plants', ()):                                                     # a crown blocks down to the ground: a height field has no under
        r, _base, crown = p.crown()
        win = T.window((p.x - r, p.y - r, p.x + r, p.y + r))
        m = np.hypot(T.GX[win] - p.x, T.GY[win] - p.y) < r
        top[win] = np.where(m, np.maximum(top[win], crown), top[win])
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
            'market hall clock': (hx, hy, spec.SQUARE_Z + 10.0)}


def promised(t, blds):
    """The lines of sight that nothing may grow into: (eye, target) from the first frame and from each overlook to every landmark it sees."""
    top = occluders(t, blds)
    eyes = [spec.FIRST_FRAME] + [(o['xy'][0], o['xy'][1], o['z'] + 1.15) for o in t['overlooks'].values()]
    points = [q for v in landmarks(t).values() for q in (v if isinstance(v, list) else [v])]
    return [(eye, q) for eye in eyes for q in points if visible(top, eye, q)]


def crosses(eye, target, x, y, r, top, stop=3.2):
    """True when the line from the eye to the target passes over (x, y) within `r` metres and under the height `top`, but for its last `stop` metres. The line may
    climb or fall, so its lower end over the circle counts."""
    (ex, ey, ez), (tx, ty, tz) = eye, target
    long = float(np.hypot(tx - ex, ty - ey))
    along = ((x - ex) * (tx - ex) + (y - ey) * (ty - ey)) / long
    aside = abs((x - ex) * (ty - ey) - (y - ey) * (tx - ex)) / long
    lowest = min(ez + (tz - ez) * min(max(s, 0.0), long) / long for s in (along - r, along + r))
    return -r < along < long - stop + r and aside < r and lowest < top


def run(t, blds):
    """The first frame, each overlook, and how much of the net sees a tower."""
    top = occluders(t, blds)
    lm = landmarks(t)
    out = {'first': {k: visible(top, spec.FIRST_FRAME, v) for k, v in lm.items()}, 'overlooks': {}}
    for id_, o in t['overlooks'].items():
        e = (o['xy'][0], o['xy'][1], o['z'] + 1.15)
        out['overlooks'][id_] = (o['text'], {k: visible(top, e, v) for k, v in lm.items()})
    seen = tot = 0
    for w in t['ways']:
        for i in range(0, len(w['p']), 8):
            e = (w['p'][i][0], w['p'][i][1], w['z'][i] + EYE)
            tot += 1
            seen += visible(top, e, lm['lighthouse']) or visible(top, e, lm['bell tower'])
    out['coverage'] = (seen, tot)
    return out


def blind_stretches(t, blds, step=8):
    """Longest run (m) of each street without a tower in view, sampled every step points (4 m). DESIGN 7.10: no more than 25 m."""
    top = occluders(t, blds); lm = landmarks(t)
    out = {}
    for w in t['ways']:
        if w['kind'] not in ('street', 'ramp'):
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


def junctions(t):
    """Where the ways of the storm night meet: [(x, y, z, the names of the ways)], one for all that meet within spec.LIGHT_AHEAD merge metres. A way that is closed, down in that
    night or indoors is none of them."""
    from shapely.geometry import LineString, Point
    ws = [w for w in t['ways'] if not w.get('closed') and w['id'] not in spec.NO_NIGHT_WAY]
    lines = {w['id']: LineString(np.asarray(w['p'], float)[:, :2]) for w in ws}
    out = []
    for w in ws:
        for i in (0, -1):
            x, y = (float(v) for v in w['p'][i][:2])
            meet = {w['id']} | {o['id'] for o in ws if lines[o['id']].distance(Point(x, y)) < o['w'] / 2 + 1.6}
            old = next((j for j in out if np.hypot(j[0] - x, j[1] - y) < spec.LIGHT_AHEAD['merge'] and abs(j[2] - w['z'][i]) < 3.0), None)
            if old:
                old[3].update(meet)
            else:
                out.append((x, y, float(w['z'][i]), meet))
    return [(x, y, z, sorted(names)) for x, y, z, names in out if len(names) > 1]


def night_lights(t):
    """What burns in the storm night whatever was changed by day: [(name, x, y, z, the way it looks, the cosine up to which it is seen)]: the shrines, the front of the church, the
    upper window of the office. The lantern of the lighthouse door, her father's lamp and the windows of the saved hang on a flag and are left out."""
    out = [(f.id, *f.xy, f.z + 1.1, f.args.get('face', (0.0, -1.0)), spec.LIGHT_AHEAD['aside']) for f in t['finds'] if f.prop == 'shrine']
    return out + [('church', *spec.NIGHT_FRONTS['church'], (1.0, 0.0), 0.3), ('office', *spec.NIGHT_FRONTS['office'], (0.0, -1.0), 0.3)]


def unlit_junctions(t, faces):
    """The junctions from which no light lies ahead in the storm night (spec.LIGHT_AHEAD; docs/DESIGN.md 6.11): [(x, y, z, the names of the ways)]. `faces` (drawn.Faces) is what is drawn
    in that night; a body looks from the meeting itself and from each of its ways `look` metres on. Rejected: the height field of `occluders`, which hid lights that are seen and
    showed one that is not."""
    k, lights, ways = spec.LIGHT_AHEAD, night_lights(t), {w['id']: w for w in t['ways']}

    def seen(eye, light):
        name, *at, face, aside = light
        to = np.array(at) - eye
        flat, far = float(np.hypot(*to[:2])), float(np.linalg.norm(to))
        if name not in spec.NIGHT_FRONTS and np.hypot(at[0] - x, at[1] - y) < k['near']:
            return False                                                                        # (the shrine of this very meeting, seen from a few steps on)
        if not 0.0 < flat <= k['far'] or -(to[0] * face[0] + to[1] * face[1]) / flat < aside:
            return False
        return faces.first(eye, to / far, far - k['body']) is None
    out = []
    for x, y, z, names in junctions(t):
        if names == k['own']:
            continue
        eyes = [(x, y, z)]
        for w in (ways[n] for n in names):
            away = np.hypot(*(np.asarray(w['p'], float)[:, :2] - (x, y)).T)
            i = int(away.argmin())
            eyes += [(*(float(v) for v in w['p'][n][:2]), float(w['z'][n])) for n in {max(i - 8, 0), max(i - 4, 0), min(i + 4, len(away) - 1), min(i + 8, len(away) - 1)} if away[n] <= k['look']]
        if not any(seen(np.array((ex, ey, ez + EYE)), light) for ex, ey, ez in eyes for light in lights):
            out.append((x, y, z, names))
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
