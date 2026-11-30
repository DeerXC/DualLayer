"""architecture_check.py - the checks of tools/layout/architecture.py (no game, no model): every building type is built many times with
different sizes and seeds, and what comes out is checked against the rules of the game (docs/DESIGN.md 7.10):
  * every polygon has 3 to 255 vertices, is planar and convex (the game cuts a polygon into a fan of triangles);
  * every material is one the town has (MATERIALS below, taken from city_model.MAT when it can be imported);
  * the proportions of a house: width of the front at least 0.8 times the height of its eaves (the old houses were 0.4 to 1.0);
  * no foothold: an upward face of a solid, more than 0.1 m2, between 1.2 m and 3.0 m up (a jump is 1.65 m, a crate 1.2 m more: 2.85 m), does
    not stand out of the house by more than 0.3 m. (A step, a bench or a counter below 1.2 m leads nowhere: the next foothold would have to be
    within 1.65 m of it and there is none.)
  * the kit (architecture.KIT): every state of every part is built and held to its tier, to what it writes in A and in B ("some" or "none" polygons that only that
    moment has), to its budget of polygons and to the rules above; and to two more: a decal lies 4 mm to 45 cm in front of its wall, and nothing a body can climb
    (an upward face of a solid between 1.2 m and 3.0 m, more than 0.1 m2) stands in front of the wall at all (the rule of a house allows the wall itself).
Run:  python tools/layout/architecture_check.py        (exit code 1 when a check fails)"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import architecture as ar

try:
    import town_style                                                          # the palette of the town (numpy only)
    MATERIALS = set(town_style.PALETTE)
except Exception:                                                              # without it: the names of the materials the library uses
    MATERIALS = {"stone", "stone_dark", "rock", "paving", "sand", "debris", "plaster0", "plaster1", "plaster2", "plaster3", "plaster4", "plaster5",
                 "plaster6", "plaster7", "chimney", "roof", "roof2", "roof3", "roof4", "copper", "shutter", "shutter2", "shutter3", "cloth",
                 "cloth2", "cloth3", "cloth4", "bloom", "wood", "door", "iron", "grass", "field", "tree", "cypress", "moss", "water", "sea",
                 "gold", "window", "lantern", "memory", "glow"}
failed = 0
checks = 0


def check(cond, what):
    global failed, checks
    checks += 1
    if not cond:
        failed += 1
        print("FAIL:", what)


def convex_planar(P):
    n = len(P)
    if n < 3 or n > 255:
        return False, "vertex count %d" % n
    N = np.cross(P[1] - P[0], P[2] - P[0])
    for i in range(1, n - 1):
        N2 = np.cross(P[i] - P[0], P[i + 1] - P[0])
        if np.linalg.norm(N2) > 1e-9 and np.linalg.norm(N) < 1e-9:
            N = N2
    ln = float(np.linalg.norm(N))
    if ln < 1e-9:
        return True, ""                                                        # a degenerate sliver: harmless (the exporter skips it)
    N = N / ln
    if float(np.abs((P - P[0]) @ N).max()) > 2e-3:
        return False, "not planar"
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
                return False, "not convex"
    return True, ""


def build(fn):
    out = []
    ar.set_emitter(lambda pts, mat, world="both", kind="solid": out.append((np.asarray(pts, float), mat, world, kind)))
    fn()
    return out


def audit(polys, name):
    bad = 0
    for P, mat, world, kind in polys:
        ok, why = convex_planar(P)
        if not ok:
            bad += 1
            if bad <= 3:
                print("   %s: %s %s %s" % (name, why, mat, np.round(P[:4], 2).tolist()))
        if mat not in MATERIALS:
            bad += 1
            print("   %s: unknown material %r" % (name, mat))
        if world not in ("both", "A", "B") or kind not in ("solid", "overlay", "water", "terrain"):
            bad += 1
            print("   %s: bad world or kind %r %r" % (name, world, kind))
    check(bad == 0, "%s: %d bad polygons" % (name, bad))


F0 = ar.Frame(0, 0, (1, 0), (0, 1), 0.0)
print("houses:")
for kind, ((w0, w1), (d0, d1), (f0, f1)) in ar.KINDS.items():
    counts = []
    ratios = []
    for i in range(40):
        W = w0 + (w1 - w0) * ar.hash01(i, 1)
        D = d0 + (d1 - d0) * ar.hash01(i, 2)
        st = ("whole", "whole", "unroofed", "ruin")[i % 4]
        fl = None if i % 3 else f1
        box = {}
        polys = build(lambda: box.update(E=ar.house(F0, kind, W, D, 500 + i * 13, fl, st, None, (1, 1), -1.5, True)[0]))
        audit(polys, "%s #%d" % (kind, i))
        counts.append((len(polys), sum(1 for p in polys if p[3] == "solid")))
        ratios.append(W / box["E"])
        # a foothold: an upward face of a solid, at most 3.0 m up, more than 0.1 m2, that goes more than 0.3 m outside the footprint
        far = 0
        for P, mat, world, kd in polys:
            if kd != "solid" or len(P) < 3:
                continue
            N = np.cross(P[1] - P[0], P[2] - P[0])
            ln = float(np.linalg.norm(N))
            if ln < 1e-9 or -N[1] / ln < 0.7:                                  # the engine: the cross product points into the solid
                continue
            top = float(P[:, 1].mean())
            if top < 1.2 or top >= 3.0:
                continue                                                       # a step, a bench or a counter (reach 1.65 m: no second step), or out of reach
            area = 0.5 * ln if len(P) == 3 else 0.5 * sum(float(np.linalg.norm(np.cross(P[k] - P[0], P[k + 1] - P[0]))) for k in range(1, len(P) - 1))
            a, b = P[:, 0], P[:, 2]
            out = max(np.max(np.abs(a) - W / 2), np.max(-b), np.max(b - D))
            if out > 0.3 and area > 0.1:
                far += 1
        check(far == 0, "%s #%d: %d upward faces between 1.2 m and 3.0 m stand out of the house by more than 0.3 m (a foothold)" % (kind, i, far))
    check(min(ratios) >= 0.8, "%s: width over eaves height is %.2f, below 0.8" % (kind, min(ratios)))
    print("  %-11s polygons %3d to %3d (solid %2d to %3d), width / eaves %.2f to %.2f" % (kind, min(c[0] for c in counts), max(c[0] for c in counts),
          min(c[1] for c in counts), max(c[1] for c in counts), min(ratios), max(ratios)))
print("landmarks:")
for name, fn in (("market hall", lambda: ar.market_hall(F0, 15.0, 9.4, "whole")), ("market hall (ruin)", lambda: ar.market_hall(F0, 15.0, 9.4, "ruin")),
                 ("clock tower", lambda: ar.clock_tower(F0, 5.6, "whole")), ("water tower", lambda: ar.water_tower(F0, 3.4, "whole")),
                 ("aqueduct", lambda: ar.aqueduct(F0, 30.0, 7.0)), ("chapel", lambda: ar.chapel(F0, 5.4, 8.2, "whole")),
                 ("chapel (ruin)", lambda: ar.chapel(F0, 5.4, 8.2, "ruin")), ("customs house", lambda: ar.dogana(F0, 26.0, 9.0, "whole"))):
    polys = build(fn)
    audit(polys, name)
    top = max(P[:, 1].max() for P, *_ in polys)
    print("  %-18s polygons %4d (solid %4d), %.1f m high" % (name, len(polys), sum(1 for p in polys if p[3] == "solid"), top))
print("kit:")
F1 = ar.Frame(0, 0, (1, 0), (0, 1), 0.0)          # a wall at b = 0 that looks toward -b (the quay), the floor at y = 0
KIT_BUILD = {
    ("crown", "whole"): lambda: ar.crown(F1, -4.5, 4.5, 8.6, 2.6, 1.2, "roof", "plaster1", "whole", 3),
    ("crown", "broken"): lambda: ar.crown(F1, -4.5, 4.5, 8.6, 2.6, 1.2, "roof", "plaster1", "broken", 3),
    ("crown", "gone"): lambda: ar.crown(F1, -4.5, 4.5, 8.6, 2.6, 1.2, "roof", "plaster1", "gone", 3),
    ("balcony", "whole"): lambda: ar.balcony_part(F1, 0.0, 3.5, 2.0, 0.95, "stone", "whole", True, 1),
    ("balcony", "fallen"): lambda: ar.balcony_part(F1, 0.0, 3.5, 2.0, 0.95, "stone", "fallen", True, 1),
    ("awning", "default"): lambda: ar.awning_part(F1, 0.0, 2.6, 2.0, 1.3, "cloth"),
    ("hoist", "default"): lambda: ar.hoist(F1, 0.0, 6.0, 1.5),
    ("tide_line", "default"): lambda: ar.tide_line(F1, -3.0, 3.0, 6.0, 0.8, 1),
    ("vine", "default"): lambda: ar.vine(F1, -2.0, 2.0, 5.0, 1),
    ("plaster_loss", "default"): lambda: ar.plaster_loss(F1, 0.0, 4.0, 1.4, 2.0, 1),
    ("breach", "default"): lambda: ar.breach(F1, 0.0, 3.7, 1.7, 2.2, 1),
    ("shutters", "closed"): lambda: ar.shutters(F1, 0.0, 4.1, 0.85, 1.45, "shutter", "closed"),
    ("shutters", "hanging"): lambda: ar.shutters(F1, 0.0, 4.1, 0.85, 1.45, "shutter", "hanging"),
    ("pot", "default"): lambda: ar.pot(F1, 0.0, -0.5, 2),
    ("lamp", "default"): lambda: ar.lamp(F1, 0.0, -1.5),
    ("bunting", "default"): lambda: ar.bunting(F1, -2.5, 2.5, 4.2, 4.0, -1.5, 1),
    ("washing", "default"): lambda: ar.washing(F1, -3.0, 3.0, 5.9, -0.35, 3),
    ("heap", "default"): lambda: ar.heap(F1, 0.0, -1.2, 0.9, 2.5, 4, "roof"),          # a height of 2.5 m is asked for: the part keeps it to 1.0
    ("crack", "default"): lambda: ar.crack(F1, 0.0, 5.0, 2.2, 5),
    ("bollard", "default"): lambda: ar.bollard(F1, 0.0, -1.0),
}


def climbable(polys):
    """How many upward faces of a solid, over 0.1 m2, have their middle between 1.2 m and 3.0 m over the floor (the reach of a jump from the ground, 1.65 m, and of a
    crate on it, 2.85 m) and lie in front of the plane of the wall (b < 0): a house may have its own wall there, a part may not."""
    far = 0
    for P, mat, world, kd in polys:
        if kd != "solid" or len(P) < 3:
            continue
        N = np.cross(P[1] - P[0], P[2] - P[0])
        ln = float(np.linalg.norm(N))
        if ln < 1e-9 or -N[1] / ln < 0.7:                                          # the engine: the cross product points into the solid
            continue
        if not (1.2 <= float(P[:, 1].mean()) < 3.0):
            continue
        area = 0.5 * sum(float(np.linalg.norm(np.cross(P[k] - P[0], P[k + 1] - P[0]))) for k in range(1, len(P) - 1))
        if area > 0.1 and float(np.min(P[:, 2])) < -1e-6:
            far += 1
    return far


WALL_PARTS = ("tide_line", "vine", "plaster_loss", "breach", "shutters", "crack")      # the flat parts: a balcony, a roof and an awning stand out of the wall by design
for name, (tier, states) in ar.KIT.items():
    check(tier in (1, 2, 3), "kit %s: tier %r is 1, 2 or 3" % (name, tier))
    for state, (a_want, b_want, budget) in states.items():
        key = (name, state)
        check(key in KIT_BUILD, "kit %s %s: has a builder in this check" % key)
        if key not in KIT_BUILD:
            continue
        ar.PART_LOG.clear()
        polys = build(KIT_BUILD[key])
        recs = [r for r in ar.PART_LOG if r["name"] == name and r["state"] == state]
        check(len(recs) == 1, "kit %s %s: built as one part (%d records)" % (name, state, len(recs)))
        if len(recs) != 1:
            continue
        r = recs[0]
        audit(polys, "kit %s %s" % key)
        check(r["tier"] == tier and r["A"] + r["B"] + r["both"] == len(polys), "kit %s %s: its record counts every polygon (%d of %d)" % (name, state, r["A"] + r["B"] + r["both"], len(polys)))
        for moment, want in (("A", a_want), ("B", b_want)):
            have = r[moment]
            check((have > 0) if want == "some" else (have == 0) if want == "none" else True,
                  "kit %s %s: polygons only %s has: %d, the table says %s" % (name, state, moment, have, want))
        if a_want == "none" and b_want == "some":                                    # a part that only B has is B and nothing else: no polygon of it is in A
            check(r["both"] == 0 and r["A"] == 0, "kit %s %s: it is B only, and %d of its polygons are in both moments, %d in A" % (name, state, r["both"], r["A"]))
        if name in ("bunting", "washing"):                                            # the same for what only A has and nothing stays of it in B
            check(r["both"] == 0 and r["B"] == 0, "kit %s %s: it is A only, and %d of its polygons are in both moments, %d in B" % (name, state, r["both"], r["B"]))
        check(len(polys) <= budget, "kit %s %s: %d polygons, the budget is %d" % (name, state, len(polys), budget))
        check(climbable(polys) == 0, "kit %s %s: %d upward faces between 1.2 m and 3.0 m in front of the wall that a body could stand on" % (name, state, climbable(polys)))
        if name in WALL_PARTS:                                                        # a decal lies between 4 mm and 45 cm in front of the wall, never behind it
            bad = sum(1 for P, m, w, kd in polys if kd != "solid" and (float(P[:, 2].max()) > -0.004 or float(P[:, 2].min()) < -0.45))
            check(bad == 0, "kit %s %s: %d decals behind the wall or more than 45 cm in front of it" % (name, state, bad))
        if name == "crown" and state != "whole":
            check(all(w == "B" for P, m, w, kd in polys if m == "wood"), "kit crown %s: the rafters that are left are B only (in A the roof covers them)" % state)
            check(any(m == "wood" for P, m, w, kd in polys), "kit crown %s: there are rafters" % state)
        if name == "heap":
            check(max(float(P[:, 1].max()) for P, m, w, kd in polys) <= 1.0 + 1e-6, "kit heap: never over 1.0 m (the step of the main path is 1.2 m)")
            check(all(w == "B" for P, m, w, kd in polys), "kit heap: all of it is B")
    print("  %-13s tier %d, %d polygons at most: %s" % (name, tier, max(s[2] for s in states.values()), ", ".join("%s (A %s, B %s)" % (s, v[0], v[1]) for s, v in states.items())))
extra = set(KIT_BUILD) - {(n, s) for n, (tr, st) in ar.KIT.items() for s in st}
check(not extra, "kit: every builder of this check is a state of the table (%s)" % sorted(extra))

print("\n%d checks, %d failed" % (checks, failed))
sys.exit(1 if failed else 0)
