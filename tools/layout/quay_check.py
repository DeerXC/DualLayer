"""quay_check.py - the checks of tools/layout/quay.py (docs/DESIGN.md 6.10, S4). The sea front is built into a list, with a stand-in for the faces of the wall and of the
work bays that city_model makes (so the check needs no full model: about 5 seconds), and what comes out is held to the rules that keep the route as it was:
  * restyle_wall changes the colour of the front of a panel and nothing else: the faces that replace it lie in its plane, cover its area exactly and tile its height,
    in A and in B;
  * the work bays go, and nothing of the wall goes with them;
  * every polygon is convex and planar, every material is the town's, and every part is what the table of the kit says (in A, in B, its tier and its budget);
  * nothing a body can stand on (an upward face of a solid between 1.2 m and 3.0 m over the ground) is added, nothing solid that the sample adds lies on the road along
    the quay edge or within 1.5 m of the stair to the gate, and every point that it adds is under the lines of sight from the first frame to the lamps of the mast;
  * the sample is a sample of what the design asks (6.10): the three tiers, parts that are A only and parts that are B only, three kinds of roof in B (whole, broken,
    gone), fronts that are worn by a fifth of their surface or so in B, heaps at the foot.
Run:  python tools/layout/quay_check.py        (exit code 1 when a check fails)"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import architecture as ar  # noqa: E402
import city_model as cm  # noqa: E402
import quay  # noqa: E402

failed = 0
checks = 0
MATERIALS = set(cm.MAT)


def check(cond, what):
    global failed, checks
    checks += 1
    if not cond:
        failed += 1
        print("FAIL:", what)


def convex_planar(P):
    """The same test as architecture_check.convex_planar: 3 to 255 vertices, planar to 2 mm, convex."""
    n = len(P)
    if n < 3 or n > 255:
        return False
    N = np.cross(P[1] - P[0], P[2] - P[0])
    for i in range(1, n - 1):
        N2 = np.cross(P[i] - P[0], P[i + 1] - P[0])
        if np.linalg.norm(N2) > 1e-9 and np.linalg.norm(N) < 1e-9:
            N = N2
    ln = float(np.linalg.norm(N))
    if ln < 1e-9:
        return True
    N = N / ln
    if float(np.abs((P - P[0]) @ N).max()) > 2e-3:
        return False
    ax = int(np.argmax(np.abs(N)))
    Q = np.delete(P, ax, axis=1)
    sign = 0
    for i in range(n):
        a, b, c = Q[i], Q[(i + 1) % n], Q[(i + 2) % n]
        z = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(z) > 1e-6:
            sg = 1 if z > 0 else -1
            if sign == 0:
                sign = sg
            elif sg != sign:
                return False
    return True


def area(P):
    return 0.5 * sum(float(np.linalg.norm(np.cross(P[i] - P[0], P[i + 1] - P[0]))) for i in range(1, len(P) - 1))


# ---- the stand-in: the front of every panel as city_model.build_wall makes it, and a work bay, and a wall face that is in the footprint of a bay and must stay
panels = quay.wall_panels(5, 8)
panels.update(quay.wall_panels(237, 241))
polys = []
fronts = {}
for i, p in panels.items():
    q = np.array([(p.fb[0], p.base, p.fb[1]), (p.fa[0], p.base, p.fa[1]), (p.fa[0], p.top, p.fa[1]), (p.fb[0], p.top, p.fb[1])], float)
    fronts[i] = q
    polys.append((q, "stone_dark", "both", "solid"))
edge = cm.HARBOUR[3] - 3.0
zb = edge + 7.1
for x, w, d in quay.WORK_BAYS:
    for lo, hi, m, wd in ((-6.45, -5.9, "stone_dark", "both"), (-3.5, -3.6 + 1.0, "wood", "A"), (-3.2, -2.9, "roof", "A")):
        polys.append((np.array([(x - w / 2, lo, zb - d / 2), (x + w / 2, lo, zb - d / 2), (x + w / 2, hi, zb + d / 2), (x - w / 2, hi, zb + d / 2)], float), m, wd, "solid"))
n_bay_polys = 3 * len(quay.WORK_BAYS)
wall_stay = np.array([(-9.0, -9.0, zb), (-8.0, -9.0, zb), (-8.0, 1.5, zb), (-9.0, 1.5, zb)], float)          # a wall face in the footprint of a bay: it is tall, it stays
polys.append((wall_stay, "stone_dark", "both", "solid"))
before = len(polys)
res = quay.build(polys)
fronts_of = quay.HOUSES + [quay.WAREHOUSE]

print("restyle:")
check(res["restyled"] == len(panels), "the front of all %d panels was restyled (%d)" % (len(panels), res["restyled"]))
left = [1 for P, m, w, k in polys if m == "stone_dark" and w == "both" and k == "solid" and len(P) == 4 and any(abs(P[:, 1].min() - pn.base) < 1e-3 and abs(P[:, 1].max() - pn.top) < 1e-3
                                                                                                        and abs(P[0][0] - pn.fb[0]) < 1e-3 for pn in panels.values())]
check(not left, "no front face is left as it was (%d)" % len(left))
for i, p in panels.items():
    h = next(hh for hh in fronts_of if i in hh["panels"])
    q = fronts[i]
    N = np.cross(q[1] - q[0], q[2] - q[0])
    N = N / np.linalg.norm(N)
    for moment in ("A", "B"):
        mine = [P for P, m, w, k in polys if w == moment and k == "solid" and len(P) == 4 and abs(P[:, 0].min() - q[:, 0].min()) < 1e-6 and abs(P[:, 0].max() - q[:, 0].max()) < 1e-6
                and abs(P[:, 2].min() - q[:, 2].min()) < 1e-6 and abs(P[:, 2].max() - q[:, 2].max()) < 1e-6 and P[:, 1].max() <= p.top + 1e-6 and P[:, 1].min() >= p.base - 1e-6]
        a_sum = sum(area(P) for P in mine)
        check(abs(a_sum - area(q)) < 1e-6, "panel %d in %s: the new faces cover %.4f m2 of %.4f" % (i, moment, a_sum, area(q)))
        check(all(float(np.abs((P - q[0]) @ N).max()) < 1e-6 for P in mine), "panel %d in %s: every new face is in the plane of the old one" % (i, moment))
        spans = sorted((float(P[:, 1].min()), float(P[:, 1].max())) for P in mine)
        check(abs(spans[0][0] - p.base) < 1e-6 and abs(spans[-1][1] - p.top) < 1e-6 and all(abs(spans[k][1] - spans[k + 1][0]) < 1e-6 for k in range(len(spans) - 1)),
              "panel %d in %s: the new faces tile the height from %.2f to %.2f without a gap or an overlap" % (i, moment, p.base, p.top))
    # the plinth and the lime wash: the same in both moments in the upper part, a damp foot in B only
    mats = {(m, w) for P, m, w, k in polys if k == "solid" and len(P) == 4 and abs(P[:, 0].min() - q[:, 0].min()) < 1e-6 and abs(P[:, 2].min() - q[:, 2].min()) < 1e-6 and P[:, 1].max() <= p.top + 1e-6}
    check((h["wash"], "A") in mats and (h["wash"], "B") in mats and ("plaster3", "B") in mats and ("plaster3", "A") not in mats, "panel %d: the lime wash of the house is in both moments, the band of salt only in B" % i)
print("  %d faces restyled in %d panels" % (res["restyled"], len(panels)))

print("work bays:")
check(res["bays"] == n_bay_polys, "the %d polygons of the work bays went (%d)" % (n_bay_polys, res["bays"]))
check(any(len(P) == 4 and np.allclose(P, wall_stay) for P, m, w, k in polys), "a wall face in the footprint of a bay, tall as the wall is, stays")

print("polygons:")
bad_shape = sum(1 for P, m, w, k in polys if not convex_planar(np.asarray(P, float)))
bad_mat = sum(1 for P, m, w, k in polys if m not in MATERIALS)
bad_kind = sum(1 for P, m, w, k in polys if w not in ("both", "A", "B") or k not in ("solid", "overlay", "water", "terrain"))
check(bad_shape == 0, "every polygon is convex and planar (%d are not)" % bad_shape)
check(bad_mat == 0, "every material is the town's (%d are not)" % bad_mat)
check(bad_kind == 0, "every world and kind is one the export knows (%d are not)" % bad_kind)

print("parts:")
seen = set()
for who, recs in res["parts"].items():
    for r in recs:
        tier, states = ar.KIT[r["name"]]
        a_want, b_want, budget = states[r["state"]]
        seen.add((r["name"], r["state"], tier))
        check(r["A"] + r["B"] + r["both"] <= budget, "%s: %s %s writes %d polygons, the budget is %d" % (who, r["name"], r["state"], r["A"] + r["B"] + r["both"], budget))
        check((r["A"] > 0) if a_want == "some" else (r["A"] == 0) if a_want == "none" else True, "%s: %s %s: polygons only A has: %d, the table says %s" % (who, r["name"], r["state"], r["A"], a_want))
        check((r["B"] > 0) if b_want == "some" else (r["B"] == 0) if b_want == "none" else True, "%s: %s %s: polygons only B has: %d, the table says %s" % (who, r["name"], r["state"], r["B"], b_want))
tiers = {t for _, _, t in seen}
names = {n for n, _, _ in seen}
a_only_parts = {n for n, s, _ in seen if ar.KIT[n][1][s][0] == "some"}
b_only_parts = {n for n, s, _ in seen if ar.KIT[n][1][s][1] == "some"}
check(tiers == {1, 2, 3}, "the sample has all three tiers of the kit (%s)" % sorted(tiers))
check(len(names) >= 14, "the sample uses %d of the %d parts of the kit (14 at least)" % (len(names), len(ar.KIT)))
check(len(a_only_parts) >= 6, "%d parts have something that only A has (6 at least): %s" % (len(a_only_parts), sorted(a_only_parts)))
check(len(b_only_parts) >= 9, "%d parts have something that only B has (9 at least): %s" % (len(b_only_parts), sorted(b_only_parts)))
crowns = sorted(r["state"] for r in res["parts"]["chandler"] + res["parts"]["net-mender"] + res["parts"]["rope-maker"] if r["name"] == "crown")
check(crowns == ["broken", "gone", "whole"], "the three houses have three kinds of roof in B: whole, broken, gone (%s)" % crowns)
print("  tiers %s; %d parts, %d with an A-only look, %d with a B-only look" % (sorted(tiers), len(names), len(a_only_parts), len(b_only_parts)))

print("what a body can stand on, and where things stand:")
ground = quay.GROUND
sol = [(np.asarray(P, float), m, w) for P, m, w, k in polys if k == "solid" and len(P) >= 3]
up = 0
for P, m, w in sol:
    N = np.cross(P[1] - P[0], P[2] - P[0])
    ln = float(np.linalg.norm(N))
    if ln < 1e-9 or -N[1] / ln < 0.7:
        continue
    y = float(P[:, 1].mean()) - ground
    if 1.2 <= y < 3.0 and area(P) > 0.1:
        up += 1
check(up == 0, "no upward face of a solid between 1.2 m and 3.0 m over the ground, over 0.1 m2 (%d)" % up)
road = [P for P, m, w, k in polys[res["first"]:] if k == "solid" and float(np.asarray(P)[:, 2].min()) < -69.5]
check(not road, "nothing solid that the sample adds lies beyond z -69.5 (the road along the quay edge is free): %d polygons" % len(road))
sc, sw, _ = cm.STREET["sea stair"]
close = 0
for P, m, w, k in polys[res["first"]:]:
    if k != "solid":
        continue
    if float(np.asarray(P)[:, 1].min()) > ground + 4.0:                                  # over the reach of a body, the corbels and the broken tops of the towers
        continue
    d = float(cm.distance_to(sc, np.asarray(P)[:, 0], np.asarray(P)[:, 2])[0].min())
    if d < sw / 2 + 1.5:
        close += 1
check(close == 0, "nothing solid that the sample adds, under 4 m over the ground, lies within 1.5 m of the stair to the gate (%d polygons)" % close)

print("the lines of sight to the mast:")
margin, where = quay.sight_margin(polys[res["first"]:])
check(margin >= 0.0, "nothing that the sample adds is in the way of the lamps of the mast from the first frame: the smallest margin is %+.2f m (at x %.1f, y %.1f, z %.1f)" % ((margin,) + where))
print("  the smallest margin over the rule of city_model.sight_cap (a point within 3.5 m of a line of sight is 0.8 m under it): %+.2f m" % margin)
for h, (x0, x1, top) in zip(quay.HOUSES, res["spans"]):
    print("  %-11s top %.1f m over the sea level of the model" % (h["name"], ground + top))

print("the wear of B:")
tot_w = tot_f = 0.0
for h in quay.HOUSES:
    wa, fr = quay.wear(h, res["parts"][h["name"]], res["panels"])
    tot_w += wa
    tot_f += fr
    kinds = sorted({r["name"] for r in res["parts"][h["name"]] if r["name"] in quay.WEAR and r["B"] > 0})
    check(wa / fr >= 0.06, "%s: %.0f%% of the surface of its front is marked by wear in B (6%% at least)" % (h["name"], 100.0 * wa / fr))
    check(len(kinds) >= 4, "%s: %d kinds of wear in B (4 at least): %s" % (h["name"], len(kinds), ", ".join(kinds)))
    print("  %-11s %4.0f%% of the surface marked, %d kinds: %s" % (h["name"], 100.0 * wa / fr, len(kinds), ", ".join(kinds)))
print("  the three fronts together: %.0f%% of the surface marked" % (100.0 * tot_w / tot_f))
check(tot_w / tot_f >= 0.12, "the three fronts together are marked by wear over %.0f%% of their surface in B (12%% at least)" % (100.0 * tot_w / tot_f))
heaps = sum(1 for who in res["parts"] for r in res["parts"][who] if r["name"] == "heap")
check(heaps >= 4, "%d heaps of fallen stone at the foot of the fronts (4 at least)" % heaps)
check(len(polys) - before <= 1600, "the sample adds %d polygons (1600 at most; the town has about 61,000)" % (len(polys) - before))

print("\n%d checks, %d failed" % (checks, failed))
sys.exit(1 if failed else 0)
