"""lure_search.py - where a lure for the north way could stand so that it is seen from the places before the way (docs/DESIGN.md 7.16, 10.2). The Rock hides the theatre from the lower town; this
searches the north of the town for the lowest point over the ground that the square behind the gate, the fish market and the rim of plan V1 can all see, in A and in B, by rays through the
clay model of the plan and the rest of the town (a binary search on the height at each place of a grid).

    python tools/layout/study/lure_search.py [--state FILE]      about 1 minute with the model in a pickle
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import layout_plans as lp  # noqa: E402
import layout_run as lr  # noqa: E402
import layout_study as ls  # noqa: E402
import city_model as cm  # noqa: E402

STATIONS = {"the square": (0.0, -3.0 + 1.7, -55.5), "the fish market": (0.0, 0.0 + 1.7, -38.0), "the rim": (0.0, 3.0 + 1.7, -27.9)}


def search(state, xs=sorted(set(range(-44, 45, 8)) | {0}), zs=range(26, 76, 8)):
    ls.ensure_state(state)
    lr.ensure_from_array()
    ctx = {w: lr.context_tris(ls.load_context(state, w)) for w in ("A", "B")}
    plan = lr.populate(lp.v1())
    ts = {w: lr.make_triset(plan, ctx[w])[0] for w in ("A", "B")}

    def seen(x, y, z):
        return all(ts[w].first_hit(e, (x, y, z), 0.6) is None for w in ts for e in STATIONS.values())
    found = []
    for x in xs:
        for z in zs:
            g = float(cm.ground(x, z))
            lo, hi = g + 2.0, g + 90.0
            if not seen(x, hi, z):
                continue
            for _ in range(7):
                mid = (lo + hi) / 2
                if seen(x, mid, z):
                    hi = mid
                else:
                    lo = mid
            found.append((hi - g, x, z, g))
    found.sort()
    return found, len(list(xs)) * len(list(zs))


def main(argv):
    state = os.path.join(HERE, "..", "..", "..", "build", "model_state.pkl")
    for i, a in enumerate(argv):
        if a == "--state":
            state = argv[i + 1]
    found, total = search(state)
    print("the lowest lure over the local ground that the square, the fish market and the rim can all see (A and B):")
    for h, x, z, g in found[:14]:
        print("  at (%3d, %3d), ground %5.1f: %4.1f m over the ground" % (x, z, g, h))
    print("%d of %d places of the grid work at all (a lure of up to 90 m over the ground)" % (len(found), total))
    mid = [(round(h, 1), z) for h, x, z, g in found if x == 0]
    print("on the axis of the theatre (x = 0): %s" % (", ".join("%.1f m at z %d" % hz for hz in mid) if mid else "none"))


if __name__ == "__main__":
    main(sys.argv[1:])
