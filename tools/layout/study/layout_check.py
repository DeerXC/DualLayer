"""layout_check.py - the checks of the map study (layout_study.py, layout_plans.py; docs/DESIGN.md 7.16). Each of the three plans is made and held to what a plan of the lower town has to be
for it to be built in the model:
  * the lots: inside the box and on their terrace, none on another, on a square, a stair, the gate or a street, each under the highest point that the reserved lines of sight allow
    (the three lamps of the mast from the first frame, and the landmarks that each plan promises from its places), and made the same way every time;
  * the stairs: none steeper than 32 degrees (docs/DESIGN.md 11), each from one terrace to the next;
  * the ways: every place can be reached from the quay, only through the gate, and the way as a line of points is on the terraces;
  * the views, measured with rays through the clay model and the rest of the town, in A and in B: the three lamps of the mast from the first frame, every landmark that a plan promises
    from a place, and, for the plan that is chosen (V1), the four lures from the first place inside the gate.
Run:  python tools/layout/study/layout_check.py [--state FILE]        (exit code 1 when a check fails; about 20 s with the model in a pickle)"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import layout_plans as lp  # noqa: E402
import layout_run as lr  # noqa: E402
import layout_study as ls  # noqa: E402
import city_model as cm  # noqa: E402

failed = 0
checks = 0


def check(cond, what):
    global failed, checks
    checks += 1
    if not cond:
        failed += 1
        print("FAIL:", what)


CHOSEN = ("V1", "V1G")           # the plans that are held to the promises of the chosen district (docs/DESIGN.md 7.16)
STAIR_MAX = 0.626          # tan 32 degrees: the stairs of docs/DESIGN.md 11


def state_path(argv):
    for i, a in enumerate(argv):
        if a == "--state":
            return argv[i + 1]
    return os.path.join(HERE, "..", "..", "..", "build", "model_state.pkl")


def lots_ok(plan):
    name = plan["name"]
    lots = plan["lots"]
    blockers = [("the gate", cm.rect(0.0, -60.6, 14.0, 7.2, 0.0))]
    blockers += [("square " + s["name"], s["poly"]) for s in plan["squares"] if s["name"] != "rim"]
    blockers += [("stair " + s["name"], ls.stair_rect(s["a"], s["b"], s["w"])) for s in plan["stairs"] if s["name"] not in ("sea stair", "gate stair")]
    bad_zone = bad_floor = bad_street = 0
    for l in lots:
        zone = "SEA" if l["tag"] == "sea front" else ls.zone_of(l["cz"])
        zlo, zhi = ls.ZONES[zone] if zone in ls.ZONES else (-99.0, 99.0)
        if l["tag"] in ("customs house", "chandlery", "harbour master"):
            zlo, zhi = ls.ZONES["T1"][0], ls.ZONES["T1"][1] + 0.2
        if any(not (ls.BOX[0] <= q[0] <= ls.BOX[2] and zlo - 0.01 <= q[1] <= zhi + 0.01) for q in l["out"]):
            bad_zone += 1
        if abs(l["floor"] - ls.terrace_y(l["cx"], l["cz"])) > 1e-6:
            bad_floor += 1
        xs = np.array([q[0] for q in l["out"]] + [l["cx"]])
        zs = np.array([q[1] for q in l["out"]] + [l["cz"]])
        for sname, (line, hw) in plan["street_lines"].items():
            if float(cm.distance_to(line, xs, zs)[0].min()) < hw + 0.1:
                bad_street += 1
                break
    check(bad_zone == 0, "%s: every lot is inside the box and on its terrace (%d are not)" % (name, bad_zone))
    check(bad_floor == 0, "%s: every lot has its floor at the height of its terrace (%d do not)" % (name, bad_floor))
    check(bad_street == 0, "%s: no lot stands on a street (%d do)" % (name, bad_street))
    ov = 0
    for i, a in enumerate(lots):
        for b in lots[i + 1:]:
            if cm.overlaps(a["out"], b["out"]):
                ov += 1
    check(ov == 0, "%s: no lot stands on another (%d pairs)" % (name, ov))
    hit = [(l["tag"], bn) for l in lots for bn, poly in blockers if cm.overlaps(l["out"], poly)]
    check(not hit, "%s: no lot stands on a square, a stair or the gate (%s)" % (name, hit[:3]))
    caps = plan["caps"]
    over = []
    for l in lots:
        top = ls.lot_top(l)
        for fn in caps:
            c = fn(l["out"])
            if c is not None and top > c + 1e-6:
                over.append((l["tag"], round(top, 2), round(c, 2)))
                break
    check(not over, "%s: every lot is under the lowest cap of the reserved lines of sight (%d are over: %s)" % (name, len(over), over[:2]))
    houses = [l for l in lots if l["cls"] != "infill"]
    check(15 <= len(houses) <= 40, "%s: %d houses (15 to 40: the lower town of the model has 16) and %d sheds" % (name, len(houses), len(lots) - len(houses)))
    check(sum(1 for l in lots if l["cls"] == "hero") == 2, "%s: two hero lots (the customs house and the one that faces it)" % name)
    return lots


def stairs_ok(plan):
    name = plan["name"]
    bad = []
    for s in plan["stairs"]:
        run = math.hypot(s["b"][0] - s["a"][0], s["b"][1] - s["a"][1])
        rise = s["y1"] - s["y0"]
        if rise / run > STAIR_MAX:
            bad.append((s["name"], round(math.degrees(math.atan(rise / run)), 1)))
    check(not bad, "%s: no stair steeper than 32 degrees %s" % (name, bad))
    ok = all(abs(s["y1"] - s["y0"] - d) < 1e-6 for s in plan["stairs"] for d in [s["y1"] - s["y0"]] if s["name"] not in ("sea stair", "gate stair")) and all(
        (s["y0"], s["y1"]) in ((ls.T1Y, ls.T2Y), (ls.T2Y, ls.T3Y)) for s in plan["stairs"] if s["name"] not in ("sea stair", "gate stair"))
    check(ok, "%s: each stair goes from one terrace to the next" % name)


def ways_ok(plan):
    name = plan["name"]
    adj = lr.graph_of(plan)
    d = lr.dijkstra(adj, "Q")
    check({"Q", "G", "R", "MS", "EN"} <= set(adj), "%s: the graph has the quay, the gate, the rim and the two ends of the upper town street (%s)" % (name, sorted({"Q", "G", "R", "MS", "EN"} - set(adj))))
    check(set(d) == set(adj), "%s: every place of the graph can be reached from the quay (%s)" % (name, sorted(set(adj) - set(d))))
    cut = {}
    for a, b, pts in plan["edges"]:
        if {a, b} != {"Q", "G"}:
            cut.setdefault(a, []).append(b)
            cut.setdefault(b, []).append(a)
    seen, todo = set(), ["G"]
    while todo:
        u = todo.pop()
        if u in seen:
            continue
        seen.add(u)
        todo.extend(cut.get(u, []))
    check("Q" not in seen, "%s: the gate is the only way from the quay: without its edge the quay is cut off" % name)
    bad = [p for p in plan["route"] + plan["route_W"] + plan["route_E"] if p[1] >= -57.0 and abs(p[2] - ls.terrace_y(p[0], p[1])) > 0.1 and not _on_stair(plan, p)]
    check(not bad, "%s: the points of the ways are at the height of their terrace or on a stair (%s)" % (name, bad[:2]))
    pts = plan["route"] + plan["route_W"] + plan["route_E"]
    check(all(ls.BOX[0] - 0.1 <= p[0] <= ls.BOX[2] + 0.1 for p in pts), "%s: the ways stay inside the study" % name)


def _on_stair(plan, p):
    for s in plan["stairs"]:
        if ls.cm.overlaps([(p[0] - 0.1, p[1] - 0.1), (p[0] + 0.1, p[1] - 0.1), (p[0] + 0.1, p[1] + 0.1), (p[0] - 0.1, p[1] + 0.1)], ls.stair_rect(s["a"], s["b"], s["w"] + 0.4)):
            return True
    return False


def main(argv):
    path = state_path(argv)
    if not os.path.exists(path):
        raise SystemExit("no model state at %s: run  python tools/layout/study/layout_run.py --state %s  (it builds the model once, about 5 minutes)" % (path, path))
    ctxA, ctxB = ls.load_context(path, "A"), ls.load_context(path, "B")
    arrA, arrB = lr.context_tris(ctxA), lr.context_tris(ctxB)
    lr.ensure_from_array()
    print("the study:")
    x0, z0, x1, z1 = ls.BOX
    inside = sum(1 for pts, m in ctxA if x0 <= pts.mean(axis=0)[0] <= x1 and z0 <= pts.mean(axis=0)[2] <= z1)
    check(inside == 0, "the model's own houses, walls and ground are taken out of the box of the study (%d polygons left)" % inside)
    for key, fn in lp.PLANS.items():
        plan = lr.populate(fn())
        again = lr.populate(fn())
        check([(round(l["cx"], 6), round(l["cz"], 6), l["floors"], l["roof"]) for l in plan["lots"]] == [(round(l["cx"], 6), round(l["cz"], 6), l["floors"], l["roof"]) for l in again["lots"]],
              "%s: the plan is made the same way every time" % key)
        lots_ok(plan)
        stairs_ok(plan)
        ways_ok(plan)
        res = lr.measure(plan, arrA, arrB)
        check(res["first_frame_lamps"]["A"] == 3 and res["first_frame_lamps"]["B"] == 3, "%s: the three lamps of the mast are seen from the first frame, in A and in B (%s)" % (key, res["first_frame_lamps"]))
        check(not res["reserved_missing"], "%s: every landmark that the plan promises from a place is seen, in A and in B (%s)" % (key, res["reserved_missing"]))
        if key in CHOSEN:
            first = list(res["views"].values())[0]
            for w in ("A", "B"):
                missing = [b for b in lr.BEACONS if b not in first[w]]
                check(not missing, "%s: the four lures are seen from the first place inside the gate in %s (missing: %s)" % (key, w, missing))
            check(res["ways_in"]["hub"] >= 3, "%s: three different ways from the first place inside the gate to the fish market (%d)" % (key, res["ways_in"]["hub"]))
            check(res["cyclomatic"] >= 2, "%s: at least two loops (%d)" % (key, res["cyclomatic"]))
        check(res["beats_main"]["longest_gap"] <= 30.0, "%s: no stretch of the main way of more than 30 m without a beat (%.0f m)" % (key, res["beats_main"]["longest_gap"]))
        print("  %s: %d lots (%d hero), %d storeys taken away by the reserved lines, quay to the fish market %.0f m" % (
            key, len(plan["lots"]), sum(1 for l in plan["lots"] if l["cls"] == "hero"), plan["lowered"], res["lengths"].get("P1", res["lengths"].get("H", 0.0))))
    print("\n%d checks, %d failed" % (checks, failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
