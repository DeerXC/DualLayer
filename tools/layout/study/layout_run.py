"""layout_run.py - runs the map study: makes the lots of each plan, casts the rays, measures, draws. See layout_study.py and layout_plans.py; docs/DESIGN.md 7.16.

    python tools/layout/study/layout_run.py [--state FILE] [--out DIR]       the numbers, the plans as figures (plan_V1.png ...) and numbers.json
    python tools/layout/study/layout_run.py --render V0 V1 V2 V3            the pictures of the model as it is and of each plan (about 5 minutes for all)
    python tools/layout/study/layout_run.py --sheets                        the three pictures that put them side by side
The first run builds the model of the town once (about 5 minutes) into build/model_state.pkl."""
import heapq
import json
import math
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import layout_study as ls  # noqa: E402
import layout_plans as lp  # noqa: E402
import city_model as cm  # noqa: E402
from render3d import Cam, Scene, render, save  # noqa: E402

# The lures that can be seen from the lower town at all (the theatre and the night bell tower are behind the Rock: measured) and that the first view after the gate is asked to show
# (docs/DESIGN.md 7.12, T5).
BEACONS = ("mast lamps", "bell tower", "clock tower", "water tower")


def highest(name):
    return max(ls.landmarks()[name], key=lambda p: p[1])


def populate(plan):
    caps = [cm.sight_cap]
    for st, names in plan["sight"].items():
        x, y, z = plan["stations"][st]
        for nm in names:
            if nm == "mast lamps":
                continue                                     # the lines of the mast are those of cm.sight_cap
            caps.append(ls.line_cap((x, y + 1.7, z), highest(nm)))
    plan["caps"] = caps
    blockers = [ls.cm.rect(0.0, -60.6, 14.0, 7.2, 0.0)]       # the gate and its towers
    for sq in plan["squares"]:
        if sq["name"] not in ("rim",):
            blockers.append(sq["poly"])
    for stz in plan["stairs"]:
        if stz["name"] not in ("sea stair", "gate stair"):
            blockers.append(ls.stair_rect(stz["a"], stz["b"], stz["w"] + 0.8))
    heroes = []
    for lot in plan["lots"]:
        f = ls.fit_to_caps(lot, caps)
        if f is not None:
            heroes.append(f)
    plan["lots"] = heroes
    for front in plan["fronts"]:
        ls.fill_front(plan, front, plan["lots"], blockers, caps)
    n_houses = len(plan["lots"])
    ls.infill(plan, plan["lots"], blockers, caps)
    plan["n_infill"] = len(plan["lots"]) - n_houses
    stair_line = np.array([(0.0, -34.3), (0.0, -29.4)])
    plan["trees"] = [(x, -31.8, 1.1, 3.6) for x in list(np.arange(-47.0, -12.0, 5.0)) + list(np.arange(13.0, 44.0, 5.0))
                     if not any(ls.cm.overlaps(ls.cm.rect(x, -31.8, 2.2, 2.2, 0.0), l["out"]) for l in plan["lots"]) and float(ls.cm.distance_to(stair_line, x, -31.8)[0]) > 4.0]
    plan["lowered"] = int(sum(l.get("lowered", 0) for l in plan["lots"] if l["cls"] != "infill"))
    return plan


# ------------------------------------------------------------------------------------------------------------------------------------- rays
def context_tris(ctx):
    out = []
    for pts, mat in ctx:
        for i in range(1, len(pts) - 1):
            out.append((pts[0], pts[i], pts[i + 1]))
    return np.asarray(out, float)


def make_triset(plan, ctx_arr):
    S = ls.build_scene(plan)
    keep = [i for i, m in enumerate(S.mats) if m not in ls.DECAL]
    T = np.asarray([S.tris[i] for i in keep], float)
    return ls.TriSet.from_array(np.concatenate([T, ctx_arr], axis=0)), len(S.tris)


def ensure_from_array():
    if hasattr(ls.TriSet, "from_array"):
        return

    def from_array(cls, T):
        o = cls.__new__(cls)
        o.a, o.b, o.c = T[:, 0], T[:, 1], T[:, 2]
        o.lo = T.min(axis=1)
        o.hi = T.max(axis=1)
        return o
    ls.TriSet.from_array = classmethod(from_array)


# ------------------------------------------------------------------------------------------------------------------------------------- the graph
def graph_of(plan):
    nodes, adj = {}, {}
    for a, b, pts in plan["edges"]:
        L = float(sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)))
        adj.setdefault(a, []).append((b, L))
        adj.setdefault(b, []).append((a, L))
    return adj


def dijkstra(adj, src):
    dist = {src: 0.0}
    q = [(0.0, src)]
    while q:
        d, u = heapq.heappop(q)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist.get(v, 1e18):
                dist[v] = d + w
                heapq.heappush(q, (d + w, v))
    return dist


def edge_disjoint_paths(plan, src, dst, cut=("Q", "G")):
    """The number of ways from src to dst that share no street (a unit flow), with the edge cut removed."""
    cap = {}
    for a, b, pts in plan["edges"]:
        if {a, b} == set(cut):
            continue
        cap[(a, b)] = cap.get((a, b), 0) + 1
        cap[(b, a)] = cap.get((b, a), 0) + 1
    flow = 0
    while True:
        prev = {src: None}
        q = [src]
        for u in q:
            for (x, y), c in cap.items():
                if x == u and c > 0 and y not in prev:
                    prev[y] = u
                    q.append(y)
        if dst not in prev:
            return flow
        v = dst
        while prev[v] is not None:
            u = prev[v]
            cap[(u, v)] -= 1
            cap[(v, u)] += 1
            v = u
        flow += 1


def poly_len(pts):
    return float(sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)))


# ------------------------------------------------------------------------------------------------------------------------------------- the numbers
def profile(ts, route, step=3.0):
    """Along a route (x, z, y points), every `step` metres: the free length to the left and to the right at the height of the eye."""
    c = np.array([(r[0], r[1]) for r in route], float)
    ys = [r[2] for r in route]
    L = cm.lengths(c)
    rows = []
    for s in np.arange(1.0, L[-1] - 0.5, step):
        p, v = cm.at(c, s / L[-1])
        i = int(np.clip(np.searchsorted(L, s) - 1, 0, len(c) - 2))
        f = (s - L[i]) / max(L[i + 1] - L[i], 1e-9)
        y = ys[i] + f * (ys[i + 1] - ys[i]) + 1.7
        n = np.array([-v[1], v[0]])
        free = []
        for sg in (-1, 1):
            h = ts.first_hit((p[0], y, p[1]), (p[0] + n[0] * sg * 30.0, y, p[1] + n[1] * sg * 30.0), 0.0)
            free.append(30.0 if h is None else h)
        rows.append((float(s), free[0], free[1]))
    return rows


def rhythm(rows, shut=4.8, wide=9.0):
    """Compression and release: a sample is shut when both sides are closer than `shut`, wide when both are farther than `wide`."""
    kind = []
    for s, a, b in rows:
        kind.append("shut" if max(a, b) < shut else "wide" if min(a, b) >= wide else "mid")
    transitions = sum(1 for i in range(1, len(kind)) if kind[i - 1] != "wide" and kind[i] == "wide")
    run = longest = 0
    for k in kind:
        run = run + 1 if k == "shut" else 0
        longest = max(longest, run)
    return dict(shut=sum(1 for k in kind if k == "shut") / max(len(kind), 1), wide=sum(1 for k in kind if k == "wide") / max(len(kind), 1), releases=transitions,
                longest_shut=longest * 3.0, length=rows[-1][0] if rows else 0.0)


def beat_gaps(plan, route):
    c = np.array([(r[0], r[1]) for r in route], float)
    L = cm.lengths(c)
    pos = []
    for name, bx, bz in plan["beats"]:
        d, i = cm.distance_to(c, bx, bz)
        if float(d) < 14.0:
            pos.append((float(L[min(int(i), len(L) - 1)]), name))
    pos.sort()
    marks = [0.0] + [p for p, _ in pos] + [float(L[-1])]
    gaps = [b - a for a, b in zip(marks[:-1], marks[1:])]
    return dict(beats=len(pos), longest_gap=max(gaps), route_length=float(L[-1]), per_100=100.0 * len(pos) / max(float(L[-1]), 1.0))


def measure(plan, ctx_A, ctx_B):
    ensure_from_array()
    res = dict(name=plan["name"], title=plan["title"])
    tsA, ntri = make_triset(plan, ctx_A)
    tsB, _ = make_triset(plan, ctx_B)
    res["triangles"] = ntri
    # what is in sight from each place
    views = {}
    for st, xyz in plan["stations"].items():
        views[st] = dict(A=ls.visible(tsA, xyz), B=ls.visible(tsB, xyz))
    res["views"] = views
    res["reserved_missing"] = {}
    for st, names in plan["sight"].items():
        for w, ts in (("A", tsA), ("B", tsB)):
            seen = views[st][w]
            miss = [n for n in names if n not in seen]
            if miss:
                res["reserved_missing"][st + " " + w] = miss
    # the first frame: the three lamps of the mast from the camera of the spawn
    sx, sy, sz, yaw, pitch = cm.SPAWN
    fx, fz = math.sin(yaw), math.cos(yaw)
    eye = (sx - fx * 3.8, sy + 2.3, sz - fz * 3.8)
    lamps = ls.landmarks()["mast lamps"]
    res["first_frame_lamps"] = {w: sum(1 for p in lamps if ts.first_hit(eye, p, 0.6) is None) for w, ts in (("A", tsA), ("B", tsB))}
    # the ways
    adj = graph_of(plan)
    d = dijkstra(adj, "Q")
    res["lengths"] = {k: round(v, 1) for k, v in d.items()}
    first = plan.get("first") or {"V1": "S1", "V2": "C1", "V3": "Y"}[plan["name"]]
    hubn = plan.get("hubnode") or {"V1": "P1", "V2": "P1", "V3": "H"}[plan["name"]]
    res["ways_in"] = {"hub": edge_disjoint_paths(plan, first, hubn, cut=("Q", "G"))}
    nE = len(plan["edges"])
    nV = len(adj)
    res["cyclomatic"] = nE - nV + 1
    res["dead_ends"] = [n for n, e in adj.items() if len(e) == 1 and n not in ("Q", "R", "MS", "EN")]
    # the rhythm and the beats along the main way, and along the two ways on
    pr = profile(tsA, plan["route"])
    res["rhythm_main"] = rhythm(pr)
    res["profile_main"] = pr
    res["rhythm_W"] = rhythm(profile(tsA, plan["route_W"]))
    res["rhythm_E"] = rhythm(profile(tsA, plan["route_E"]))
    res["beats_main"] = beat_gaps(plan, plan["route"])
    # the work
    cls = {"hero": 0, "standard": 0, "far": 0, "infill": 0}
    main = np.array([(r[0], r[1]) for r in plan["route"] + plan["route_W"] + plan["route_E"]], float)
    for lot in plan["lots"]:
        if lot["cls"] == "hero":
            cls["hero"] += 1
        elif lot["cls"] == "infill":
            cls["infill"] += 1
        else:
            dist = float(cm.distance_to(main, lot["cx"], lot["cz"])[0])
            near = lot["tag"] != "sea front" and dist <= 16.0
            cls["standard" if near else "far"] += 1
    res["lots"] = cls
    res["lots_total"] = len(plan["lots"]) - cls["infill"]
    res["storeys_lowered"] = plan["lowered"]
    res["dropped"] = plan["dropped"]
    res["effort"] = round(cls["hero"] * 1.0 + cls["standard"] * 0.15 + cls["far"] * 0.03 + cls["infill"] * 0.01, 2)
    return res


# ------------------------------------------------------------------------------------------------------------------------------------- pictures
def view_scene(plan, ctx, eye, target):
    S = ls.build_scene(plan)
    ls.add_sea_and_quay(S)
    look = np.array([target[0] - eye[0], target[2] - eye[2]], float)
    look /= max(float(np.linalg.norm(look)), 1e-9)
    n = ls.add_context(S, ctx, (eye[0], eye[2]), 125.0, (look[0], look[1]))
    return S, n


def draw(plan, ctx, key, path, size=(1400, 800), ss=1):
    eye, target, fov = plan["cameras"].get(key) or COMMON_CAMERAS[key]
    S, n = view_scene(plan, ctx, eye, target)
    cam = Cam(eye, target, fov, size[0], size[1])
    im = render(S, "A", cam, ls.CLAY, ls.KINDS, (), ss=ss, shadow_res=2048, shadow_box=((-56.0, -12.0, -70.0), (50.0, 30.0, -22.0)))
    save(im, path)
    return len(S.tris)


COMMON_CAMERAS = {"bird": ((-30.0, 46.0, -118.0), (2.0, -1.0, -46.0), 52.0)}


def load_full_context(state_path, world):
    """The whole model, in clay, with nothing taken out: what the town is now (the plan V0 of the pictures)."""
    st = pickle.load(open(state_path, "rb"))
    out = []
    for pts, mat, w, kind in st["POLYS"]:
        if kind not in ("solid", "terrain") or w not in (world, "both") or len(pts) < 3 or mat not in ls.town_style.PALETTE:
            continue
        c = np.mean(pts, axis=0)
        if c[2] < -73.5 and c[1] < -7.5:
            continue
        cls = ls.town_style.PALETTE[mat][1]
        m = "c_ground" if (kind == "terrain" or mat in ("paving", "grass", "field", "sand", "rock", "water")) else ls._CLASS_TO_CLAY.get(cls, "c_wall")
        if mat.startswith("roof"):
            m = "c_roof"
        out.append((np.asarray(pts, float), m))
    return out


def draw_now(ctx_full, eye, target, fov, path, size=(1400, 800), ss=2):
    S = Scene()
    ls.add_sea_and_quay(S)
    look = np.array([target[0] - eye[0], target[2] - eye[2]], float)
    look /= max(float(np.linalg.norm(look)), 1e-9)
    ls.add_context(S, ctx_full, (eye[0], eye[2]), 125.0, (look[0], look[1]))
    im = render(S, "A", Cam(eye, target, fov, size[0], size[1]), ls.CLAY, ls.KINDS, (), ss=ss, shadow_res=2048, shadow_box=((-56.0, -12.0, -70.0), (50.0, 30.0, -22.0)))
    save(im, path)


def plan_figure(plan, res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    fig, ax = plt.subplots(figsize=(14, 7.4), dpi=110)
    ax.set_facecolor((0.93, 0.90, 0.85))
    x0, z0, x1, z1 = ls.BOX
    for zlo, zhi, col in ((ls.Z_WALL, ls.Z_T12, (0.88, 0.82, 0.74)), (ls.Z_T12, ls.Z_T23, (0.92, 0.87, 0.80)), (ls.Z_T23, z1, (0.96, 0.92, 0.86))):
        ax.add_patch(MPoly([(x0, zlo), (x1, zlo), (x1, zhi), (x0, zhi)], closed=True, fc=col, ec="none", zorder=0))
    ax.add_patch(MPoly([(x0, -73.0), (x1, -73.0), (x1, -64.0), (x0, -64.0)], closed=True, fc=(0.80, 0.84, 0.86), ec="none", zorder=0))
    ax.text(x0 + 1, -69, "the quay (-6.2 m)", fontsize=8, color=(0.3, 0.3, 0.3))
    ax.text(x0 + 1, -53, "terrace 1 (-3 m)", fontsize=8, color=(0.4, 0.35, 0.3))
    ax.text(x0 + 1, -38, "terrace 2 (0 m)", fontsize=8, color=(0.4, 0.35, 0.3))
    ax.text(x0 + 1, -27.7, "rim (+3 m) and the gorge", fontsize=8, color=(0.4, 0.35, 0.3))
    for sq in plan["squares"]:
        ax.add_patch(MPoly(sq["poly"], closed=True, fc=(0.78, 0.72, 0.66), ec=(0.4, 0.35, 0.3), lw=0.8, zorder=1))
    for name, st in plan["streets"].items():
        pts = np.array(st["pts"])
        ax.plot(pts[:, 0], pts[:, 1], color=(0.55, 0.48, 0.42), lw=st["w"] * 1.9, solid_capstyle="butt", zorder=1)
    for sz in plan["stairs"]:
        ax.add_patch(MPoly(ls.stair_rect(sz["a"], sz["b"], sz["w"]), closed=True, fc=(0.70, 0.64, 0.58), ec=(0.35, 0.3, 0.25), lw=0.6, hatch="////", zorder=2))
    for lot in plan["lots"]:
        hero = lot["cls"] == "hero"
        col = (0.93, 0.74, 0.40) if hero else {1: (0.88, 0.80, 0.70), 2: (0.82, 0.72, 0.62), 3: (0.76, 0.64, 0.54)}[min(lot["floors"], 3)]
        ax.add_patch(MPoly(lot["out"], closed=True, fc=col, ec=(0.30, 0.24, 0.20), lw=0.7 if not hero else 1.4, zorder=3))
    r = np.array([(a[0], a[1]) for a in plan["route"]])
    ax.plot(r[:, 0], r[:, 1], color=(0.75, 0.12, 0.15), lw=2.4, zorder=5)
    for key, col in (("route_W", (0.15, 0.40, 0.75)), ("route_E", (0.15, 0.55, 0.30))):
        q = np.array([(a[0], a[1]) for a in plan[key]])
        ax.plot(q[:, 0], q[:, 1], color=col, lw=2.0, ls="--", zorder=5)
    for name, bx, bz in plan["beats"]:
        ax.plot(bx, bz, "o", color=(0.10, 0.10, 0.10), ms=4, zorder=6)
        ax.text(bx + 0.8, bz + 0.8, name, fontsize=6.5, color=(0.10, 0.10, 0.10), zorder=7)
    for st, xyz in plan["stations"].items():
        ax.plot(xyz[0], xyz[2], "*", color=(0.85, 0.35, 0.05), ms=11, zorder=8)
    for lm, dx, dz in (("clock tower", -38, 14.45), ("water tower", 84, 26), ("bell tower", 0, 8)):
        pass
    ax.set_xlim(x0 - 2, x1 + 2)
    ax.set_ylim(-76, z1 + 2)
    ax.set_aspect("equal")
    ax.set_title("%s: %s   (red: the main way from the quay to the rim, blue and green dashes: the ways on; stars: where the views are read; yellow: the hero lots; the darker the clay, the more storeys)" % (plan["name"], plan["title"]), fontsize=8.5)
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------------------------------------------- the report
def report(results):
    print("\n%-4s %-30s" % ("", "") + "".join("%-34s" % r["name"] + " " for r in results))
    def row(label, fn):
        print("%-44s" % label + "".join("%-36s" % fn(r) for r in results))
    row("the first view after the gate: beacons in A", lambda r: "%d of 4: %s" % (sum(1 for b in BEACONS if b in list(r["views"].values())[0]["A"]), ", ".join(b for b in BEACONS if b in list(r["views"].values())[0]["A"])))
    row("  in B", lambda r: "%d of 4" % sum(1 for b in BEACONS if b in list(r["views"].values())[0]["B"]))
    row("at the hub: beacons in A / in B", lambda r: "%d / %d (of 4)" % tuple(sum(1 for b in BEACONS if b in [v for k, v in r["views"].items() if k == r["hubkey"]][0][w]) for w in ("A", "B")))
    row("the mast lamps from the first frame (A, B)", lambda r: "%d and %d of 3" % (r["first_frame_lamps"]["A"], r["first_frame_lamps"]["B"]))
    row("the quay to the hub (m)", lambda r: "%.0f" % r["lengths"][r["hubnode"]])
    row("the quay to the rim belvedere (m)", lambda r: "%.0f" % r["lengths"]["R"])
    row("the quay to the foot of the market stairs (m)", lambda r: "%.0f" % r["lengths"]["MS"])
    row("the quay to the east end (m)", lambda r: "%.0f" % r["lengths"]["EN"])
    row("ways from the first place inside the gate to the fish market", lambda r: "%d" % r["ways_in"]["hub"])
    row("loops (cyclomatic number); dead ends", lambda r: "%d; %s" % (r["cyclomatic"], ", ".join(r["dead_ends"]) or "none"))
    row("the main way: shut / wide (share), releases", lambda r: "%.0f%% / %.0f%%, %d" % (100 * r["rhythm_main"]["shut"], 100 * r["rhythm_main"]["wide"], r["rhythm_main"]["releases"]))
    row("  the longest shut run (m)", lambda r: "%.0f" % r["rhythm_main"]["longest_shut"])
    row("beats on the main way; the longest gap (m)", lambda r: "%d; %.0f of %.0f m" % (r["beats_main"]["beats"], r["beats_main"]["longest_gap"], r["beats_main"]["route_length"]))
    row("lots: hero / standard / far (and sheds)", lambda r: "%d / %d / %d (%d)" % (r["lots"]["hero"], r["lots"]["standard"], r["lots"]["far"], r["lots"]["infill"]))
    row("storeys taken away by the reserved lines", lambda r: "%d (dropped %d)" % (r["storeys_lowered"], r["dropped"]))
    row("effort (hero 1, standard 0.15, far 0.03, shed 0.01)", lambda r: "%.2f" % r["effort"])
    row("reserved views that fail", lambda r: "%s" % (r["reserved_missing"] or "none"))


def render_plan(key, state, out, ss=2):
    """Every camera of a plan (V1, V2, V3) or of the model as it is (V0), at 2x antialiasing: about 30 to 90 s a picture."""
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    if key == "V0":
        ctx = load_full_context(state, "A")
        cams = {"gate": ((-1.0, -3.1 + 1.7, -56.0), (0.0, 12.0, -34.0), 70.0), "hub": ((-4.0, 0.0 + 1.7, -42.0), (0.0, 12.0, -22.0), 70.0), "bird": COMMON_CAMERAS["bird"]}
        for name, (e, tg, f) in cams.items():
            draw_now(ctx, e, tg, f, os.path.join(out, "render_V0_%s.png" % name), ss=ss)
            print(key, name, "%.0f s" % (time.time() - t0), flush=True)
        return
    ctx = ls.load_context(state, "A")
    plan = populate(lp.PLANS[key]())
    for name in list(plan["cameras"]) + ["bird"]:
        n = draw(plan, ctx, name, os.path.join(out, "render_%s_%s.png" % (key, name)), ss=ss)
        print(key, name, n, "triangles, %.0f s" % (time.time() - t0), flush=True)


def make_sheets(out):
    """One picture for each camera with the model as it is and the three plans side by side (2 x 2)."""
    from PIL import Image, ImageDraw, ImageFont
    font = None
    for name in ("arial.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, 22)
            break
        except OSError:
            continue
    labels = [("V0", "now: the model as it is"), ("V1", "V1  the trident square"), ("V2", "V2  the spine and its courts"), ("V3", "V3  the yard and the grand stair")]
    W, H = 900, 514
    for cam in ("gate", "hub", "bird"):
        img = Image.new("RGB", (2 * W, 2 * H), (24, 24, 28))
        d = ImageDraw.Draw(img)
        for i, (v, lab) in enumerate(labels):
            p = os.path.join(out, "render_%s_%s.png" % (v, cam))
            if not os.path.exists(p):
                continue
            x, y = (i % 2) * W, (i // 2) * H
            img.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (x, y))
            d.rectangle([x, y, x + W, y + 34], fill=(20, 20, 24))
            d.text((x + 10, y + 5), lab, fill=(255, 255, 255), font=font)
        img.save(os.path.join(out, "sheet_%s.png" % cam))
        print("sheet_%s.png" % cam)


def make_grown_sheets(out):
    """V1 as a diagram next to V1G grown, from the same cameras: one picture each for the gate, the fish market and the sea."""
    from PIL import Image, ImageDraw, ImageFont
    font = None
    for name in ("arial.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, 22)
            break
        except OSError:
            continue
    W, H = 900, 514
    for cam in ("gate", "hub", "bird"):
        img = Image.new("RGB", (2 * W, H), (24, 24, 28))
        d = ImageDraw.Draw(img)
        for i, (v, lab) in enumerate((("V1", "V1  the trident square (as a diagram)"), ("V1G", "V1G  the same ways, grown"))):
            p = os.path.join(out, "render_%s_%s.png" % (v, cam))
            if not os.path.exists(p):
                continue
            img.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (i * W, 0))
            d.rectangle([i * W, 0, i * W + W, 34], fill=(20, 20, 24))
            d.text((i * W + 10, 5), lab, fill=(255, 255, 255), font=font)
        img.save(os.path.join(out, "sheet_V1_vs_V1G_%s.png" % cam))
        print("sheet_V1_vs_V1G_%s.png" % cam)


def main(argv):
    out = os.path.join(HERE, "..", "..", "..", "docs", "images", "study", "layout")
    state = os.path.join(HERE, "..", "..", "..", "build", "model_state.pkl")
    for i, a in enumerate(argv):
        if a == "--state":
            state = argv[i + 1]
        if a == "--out":
            out = argv[i + 1]
    os.makedirs(out, exist_ok=True)
    ls.ensure_state(state)
    if "--render" in argv:
        for key in argv[argv.index("--render") + 1:]:
            if key.startswith("--"):
                break
            render_plan(key, state, out)
        return
    if "--sheets" in argv:
        make_sheets(out)
        make_grown_sheets(out)
        return
    t0 = time.time()
    ctxA = ls.load_context(state, "A")
    ctxB = ls.load_context(state, "B")
    arrA, arrB = context_tris(ctxA), context_tris(ctxB)
    print("context: %d polygons in A, %d in B (%.0f s)" % (len(ctxA), len(ctxB), time.time() - t0), flush=True)
    results = []
    for key, fn in lp.PLANS.items():
        plan = populate(fn())
        res = measure(plan, arrA, arrB)
        res["hubkey"] = plan.get("hubkey") or {"V1": "the fish market", "V2": "the fish market", "V3": "the top of the grand stair"}[key]
        res["hubnode"] = {"V1": "S1", "V1G": "S1", "V2": "P1", "V3": "H"}[key]
        results.append(res)
        plan_figure(plan, res, os.path.join(out, "plan_%s.png" % key))
        print(key, "measured (%.0f s)" % (time.time() - t0), flush=True)
    report(results)
    json.dump([{k: v for k, v in r.items() if k != "profile_main"} for r in results], open(os.path.join(out, "numbers.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
