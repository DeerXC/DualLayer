"""quay_preview.py - pictures of the sea front of the harbour (tools/layout/quay.py) in A and in B, from the cameras of the sample (docs/DESIGN.md 6.10, S4):
the first frame of the game, the first house close by, the quay looking west, the second and third houses, the sea gate, the customs house, the quay from the sea.

    python tools/layout/quay_preview.py                 builds the whole model (about 4 minutes), dresses the sea front, draws every view into docs/images/quay/
    python tools/layout/quay_preview.py --cache FILE    keeps the built model in FILE (a pickle) and reads it from there next time (seconds)
    python tools/layout/quay_preview.py spawn west      only these views

The pictures are those of the model's own renderer (flat colour, an outline on every edge, no ink lines, no hard steps of the sun, no shadows): they show
what is where and in which colour, not the look of the game."""
import inspect
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import city_model as cm  # noqa: E402
import quay  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "docs", "images", "quay")
Q = cm.QUAY_Y
# previews only: the renderer paints back to front by the middle of a polygon, so a window would be painted under the wall that it lies on; a decal is drawn over
# its wall here (the game has a depth buffer and does not need this). The same patch as architecture_preview.py.
_src = inspect.getsource(cm.render)
_old = 'elif kind == "overlay":\n            depth += 0.8'
if _old in _src:
    exec(_src.replace(_old, 'elif kind == "overlay":\n            depth -= 0.9'), cm.__dict__)


def views():
    sx, sy, sz, yaw, pitch = cm.SPAWN
    fx, fz = np.sin(yaw), np.cos(yaw)
    eye = (sx - fx * 3.8, sy + 2.3, sz - fz * 3.8)                                   # the camera of the first frame: behind and over the body
    tgt = (sx + fx * 10.0, sy + 1.6 + np.tan(pitch) * 10.0, sz + fz * 10.0)
    return {
        "spawn": ("quay_%s_spawn.png", eye, tgt, 70.0, True, "%s: the first frame"),
        "chandler": ("quay_%s_chandler.png", (14.8, Q + 2.0, -72.8), (12.2, Q + 3.6, -64.2), 66.0, True, "%s: the first house"),
        "west": ("quay_%s_west.png", (-1.5, Q + 2.0, -71.5), (-13.5, Q + 3.4, -64.0), 64.0, True, "%s: the quay looking west"),
        "netmender": ("quay_%s_netmender.png", (-13.5, Q + 1.8, -72.0), (-13.2, Q + 3.8, -64.0), 62.0, True, "%s: the second and third houses"),
        "gate": ("quay_%s_gate.png", (0.0, Q + 1.8, -73.0), (0.0, Q + 6.0, -62.0), 70.0, True, "%s: the sea gate"),
        "customs": ("quay_%s_customs.png", (21.0, Q + 1.8, -73.0), (22.0, Q + 3.2, -64.5), 62.0, True, "%s: the customs house"),
        "sea": ("quay_%s_sea.png", (4.0, Q + 5.0, -108.0), (6.0, Q + 3.0, -64.0), 52.0, False, "%s: the quay from the sea"),
    }


def build_model(cache):
    if cache and os.path.exists(cache):
        st = pickle.load(open(cache, "rb"))
        cm.POLYS[:] = st["POLYS"]
        print("model read from %s (%d polygons)" % (cache, len(cm.POLYS)), flush=True)
        return
    t = time.time()
    cm.build_all()
    print("model built: %d polygons in %.0f s" % (len(cm.POLYS), time.time() - t), flush=True)
    if cache:
        pickle.dump(dict(POLYS=cm.POLYS), open(cache, "wb"))


def main(argv):
    cache = None
    if "--cache" in argv:
        i = argv.index("--cache")
        cache = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    build_model(cache)
    before = len(cm.POLYS)
    res = quay.build(cm.POLYS)
    print("sea front: %d wall faces restyled, %d polygons of the work bays taken out, %d polygons in all added" % (res["restyled"], res["bays"], len(cm.POLYS) - before), flush=True)
    cm.POLYS.extend(cm.thing_polys("shut"))
    os.makedirs(OUT, exist_ok=True)
    vs = views()
    for key in (argv or list(vs)):
        name, eye, tgt, fov, vfov, title = vs[key]
        for w in ("A", "B"):
            n = cm.render(w, os.path.join(OUT, name % w), eye, tgt, fov, (1400, 800), title % w, vertical_fov=vfov)
            print("  %s: %d polygons drawn" % (name % w, n), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
