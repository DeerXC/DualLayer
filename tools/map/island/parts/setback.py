"""Room for the rock beside a way (docs/DESIGN.md 7.13): where a cliff stands so near a way that the rock (rockskin.py), which keeps clear of the way, has no place before it, the
hill is cut back. The rock then stands in the room between, in the blocks and leaves of every other cliff; before, the bare ground showed there as large smooth sheets.

    cut_back  the ground t['Hc'] lowered there to the foot of its cliff

The ways, the houses, the walls and all ground near them keep their height. The numbers are land.SETBACK.
"""
import numpy as np
import shapely
from scipy.ndimage import binary_dilation, binary_propagation, distance_transform_edt, grey_erosion, maximum_filter, minimum_filter
from shapely import contains_xy
from shapely.geometry import LineString

from .. import land as L, terrain as T


def disk(metres):
    k = int(np.ceil(metres / T.RES))
    j, i = np.mgrid[-k:k + 1, -k:k + 1]
    return np.hypot(i, j) * T.RES <= metres + 1e-6


def cut_back(t, blds):
    """Cuts t['Hc'], and keeps in each building as `low` the lowest ground in its plan before it: where a house stands on the brim the cliff goes back under it."""
    c, H = L.SETBACK, t['Hc']
    for b in blds:
        b['low'] = float(H[contains_xy(b['poly'], T.GX, T.GY)].min(initial=np.inf))
    way = t['lane'] | t['quay'] | t['flights'] | t['stairm']
    held = way | t['terraced'] | t['hole'] | t['kept'] | t['paved'] | ~t['land']
    for pc in t['cut_walls']:                                              # a wall and its ledge stay as they were fitted (not the ground past its end)
        held |= contains_xy(LineString(pc['p']).buffer(c['wall'], cap_style='flat'), T.GX, T.GY)
    for x0, y0, x1, y1 in L.BANKS['leave']:
        held |= (T.GX > x0) & (T.GX < x1) & (T.GY > y0) & (T.GY < y1)
    low = grey_erosion(H, footprint=disk(c['back']))
    beside, at = distance_transform_edt(~way, return_indices=True)
    beside, level = beside * T.RES, H[tuple(at)]                            # and only what stands over the way: under it the bank that bears it would go
    low = np.maximum(low, level)
    size = 2 * int(round(L.BANKS['window'] / T.RES)) + 1
    high = maximum_filter(H, size) - minimum_filter(H, size) >= L.BANKS['most']       # (a lower face is a wall of laid stone, parts/banks.py)
    slope = c['slope']                                                      # beside the ways named there a steep slope goes back too, not a sheer cliff alone
    named = np.zeros(H.shape, bool)
    for w in t['ways']:
        if w['id'] in slope['ways']:
            size = 2 * int(round(slope['window'] / T.RES)) + 1
            by = shapely.distance(LineString(w['p']), shapely.points(T.GX, T.GY)) < 0.5 * w['w'] + c['reach']
            named |= by
            high |= by & (maximum_filter(H, size) - minimum_filter(H, size) >= slope['rise'])
    near = ~held & (H - low > c['rest']) & (beside < c['reach']) & (~t['footprint'] | (H - low > c['under']))
    cut = binary_propagation(near & high & (H - low > c['rise']) & (beside < c['close']), mask=near & binary_dilation(high, iterations=2))   # with the lower points round it: one left standing came through the rock as a spike
    t['was'], t['back'] = H, cut & named                                    # what rockskin.put_back builds up again in rock
    t['Hc'] = np.where(cut, low, H)
    print('set back: %d points' % cut.sum())
