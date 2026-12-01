"""street_check.py - the checks of the study of a street in volumes (tools/map/house_study.py; docs/DESIGN.md 6.12). The scene is built and held to the rules that
make a building of volumes fit the game, without drawing a picture (about 2 seconds):
  * the scene is the same every time it is built, every number is finite, every material is one of the palette, every world is A, B or both;
  * a house has the budget of its tier in each moment (the hero house 6,000 triangles, any other house 4,500: start values, to be replaced by what the game measures);
  * no foothold: a horizontal face of more than 0.05 m2 (half of a quad of 0.1 m2) whose middle is between 1.2 m and 3.0 m up does not stand more than 0.3 m out of the
    front of its house (a jump reaches 1.65 m and a crate 1.2 m more); cloth, leaves, flowers, rope and the landscape are drawn and not solid;
  * real reveals: the glass, the door and the back of a shop lie at least 0.25 m behind the front of the wall (a window is a hole with depth, not a picture on a wall);
  * a house differs between A and B: something only A has (what was taken away), something only B has (what the years left), and a damage level in B that is the number
    of kinds of loss that it shows: bare stone, fallen stone and tile, overgrowth, loose or broken fixtures, structure taken away (a kind counts from 10 triangles). The
    level of each house must not fall below what it had in the pictures that were judged (LEVEL below), and the hero house keeps 28% of its triangles only in B (31% in the pictures).
Run:  python tools/dlmap.py street        (and as a row of `python tools/dlmap.py check`)"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import house_study as hs  # noqa: E402
from checks import Report  # noqa: E402


HOUSES = ("main", "left", "right")
HERO = "main"
BUDGET = {"hero": 6000, "house": 4500}
SOFT = {"cloth_red", "cloth_cream", "cloth_blue", "cloth_ochre", "leaf", "leaf_dark", "bloom", "bloom2", "scrub", "rope", "puddle"}   # drawn, not solid
LANDSCAPE = {"hill", "sea"}
REVEAL = {"glass", "glass_lit", "glass_warm", "door", "interior"}      # what lies at the back of an opening
REVEAL_DEPTH = 0.25
FOOT_BAND = (1.2, 3.0)
FOOT_OUT = 0.3
FOOT_AREA = 0.05
STRUCTURE = {"roof", "roof2", "plaster_m", "plaster_l", "plaster_r", "stone", "stone_dark", "stone_b", "wood", "door", "shutter_blue", "shutter_green", "shutter_red", "iron"}
FIXTURES = {"wood", "iron", "shutter_blue", "shutter_green", "shutter_red"}
KIND_MIN = 10          # a kind of loss counts from this many triangles
LEVEL = {"main": 5, "left": 2, "right": 4}      # the damage level of each house in the pictures of 2026-11-30 (docs/DESIGN.md 6.12): a sea-front house shows all five kinds
HERO_B_ONLY = 0.28


def arrays():
    T = np.asarray(hs.S.tris, float)
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(cr, axis=1)
    return dict(T=T, M=np.array(hs.S.mats), W=np.array(hs.S.worlds), C=T.mean(axis=1), area=0.5 * ln, n=cr / np.maximum(ln, 1e-12)[:, None])


def footholds(a):
    """The triangles that a body could stand on and that stand too far out: (group, index, material, how far out)."""
    out = []
    lo, hi = FOOT_BAND
    for g, (first, last) in hs.GROUPS.items():
        zf = hs.FRONT_Z.get(g)
        for i in range(first, last):
            if abs(a["n"][i][1]) <= 0.7 or not (lo <= a["C"][i][1] < hi) or a["area"][i] <= FOOT_AREA:
                continue
            if a["M"][i] in SOFT or a["M"][i] in LANDSCAPE:
                continue
            far = (zf - float(a["T"][i][:, 2].min())) if zf is not None else 99.0           # the fronts face -z: out is toward -z
            if far > FOOT_OUT:
                out.append((g, i, str(a["M"][i]), far))
    return out


def shallow(a):
    """The glass, doors and shop backs of a house that lie less than REVEAL_DEPTH behind its front."""
    out = []
    for g in HOUSES:
        first, last = hs.GROUPS[g]
        zf = hs.FRONT_Z[g]
        for i in range(first, last):
            if a["M"][i] in REVEAL and float(a["T"][i][:, 2].min()) < zf + REVEAL_DEPTH - 1e-6:
                out.append((g, i, str(a["M"][i]), float(a["T"][i][:, 2].min()) - zf))
    return out


def kinds_of_loss(a, g):
    """{kind of loss: triangles} for a house, from what only A or only B has."""
    first, last = hs.GROUPS[g]
    w, m, c, nn = a["W"][first:last], a["M"][first:last], a["C"][first:last], a["n"][first:last]
    return {
        "structure taken away": int(((w == "A") & np.isin(m, list(STRUCTURE))).sum()),
        "fallen stone and tile": int(((w == "B") & np.isin(m, ["debris", "roof", "stone", "stone_dark"]) & (c[:, 1] < 1.0)).sum()),
        "overgrowth": int(((w == "B") & np.isin(m, ["leaf", "leaf_dark"])).sum()),
        "loose or broken fixtures": int(((w == "B") & np.isin(m, list(FIXTURES)) & (c[:, 1] > 3.0)).sum()),
        "bare stone": int(((w == "B") & (m == "stone_b") & (np.abs(nn[:, 2]) > 0.99)).sum()),
    }


def check_street(say=lambda *a: None):
    """Builds the street of the study twice and holds it to the rules above. `say` gets the numbers as they are found (print, for `dlmap street`). Returns the Report."""
    check = Report()
    say("the scene:")
    hs.build()
    first_build = arrays()
    hs.build()
    again = arrays()
    check(first_build["T"].shape == again["T"].shape and bool(np.array_equal(first_build["T"], again["T"])) and list(first_build["M"]) == list(again["M"]) and
          list(first_build["W"]) == list(again["W"]), "the scene is the same every time it is built (%d triangles)" % len(first_build["T"]))
    a = again
    check(bool(np.isfinite(a["T"]).all()), "every coordinate is finite")
    check(int((a["area"] < 1e-9).sum()) <= 5, "at most 5 triangles of no area (%d of %d)" % (int((a["area"] < 1e-9).sum()), len(a["T"])))
    unknown = sorted(set(a["M"]) - set(hs.PAL))
    check(not unknown, "every material is one of the palette (unknown: %s)" % unknown)
    check(set(a["W"]) <= {"both", "A", "B"}, "every world is A, B or both (%s)" % sorted(set(a["W"])))
    check(set(hs.KINDS) <= set(hs.PAL), "every material that is painted has a colour (%s)" % sorted(set(hs.KINDS) - set(hs.PAL)))
    check(sorted(hs.GROUPS) == sorted(["street", "far_town", "main", "left", "right"]) and sum(b - f for f, b in hs.GROUPS.values()) == len(a["T"]),
          "the five parts of the scene cover every triangle once")

    say("budgets (triangles in a moment: what both have and what only that moment has):")
    for g in HOUSES:
        f, b = hs.GROUPS[g]
        w = a["W"][f:b]
        in_a = int(((w == "both") | (w == "A")).sum())
        in_b = int(((w == "both") | (w == "B")).sum())
        limit = BUDGET["hero"] if g == HERO else BUDGET["house"]
        say("  %-6s A %5d, B %5d (limit %d)" % (g, in_a, in_b, limit))
        check(in_a <= limit and in_b <= limit, "%s: %d in A and %d in B, the budget of its tier is %d" % (g, in_a, in_b, limit))
    whole = {m: int(((a["W"] == "both") | (a["W"] == m)).sum()) for m in ("A", "B")}
    say("  the whole scene: A %d, B %d" % (whole["A"], whole["B"]))

    say("footholds and reveals:")
    bad = footholds(a)
    check(not bad, "no foothold: %d horizontal faces between 1.2 m and 3.0 m stand more than 0.3 m out of a front %s" % (len(bad), bad[:3]))
    bad = shallow(a)
    check(not bad, "every glass, door and shop back lies 0.25 m or more behind the front: %d do not %s" % (len(bad), bad[:3]))
    glass = sum(1 for g in HOUSES for i in range(*hs.GROUPS[g]) if a["M"][i] in REVEAL)
    check(glass >= 100, "the houses have glass and doors to be held to it (%d triangles)" % glass)

    say("A and B:")
    for g in HOUSES:
        f, b = hs.GROUPS[g]
        w = a["W"][f:b]
        only_a, only_b = int((w == "A").sum()), int((w == "B").sum())
        share = only_b / float(b - f)
        k = {name: n for name, n in kinds_of_loss(a, g).items() if n >= KIND_MIN}
        check(only_a > 0 and only_b > 0, "%s has something only A has (%d) and something only B has (%d)" % (g, only_a, only_b))
        check(len(k) >= LEVEL[g], "%s: damage level %d, %d or more is asked (%s)" % (g, len(k), LEVEL[g], ", ".join(sorted(k))))
        if g == HERO:
            check(share >= HERO_B_ONLY, "%s: %.0f%% of its triangles are only in B (%.0f%% or more)" % (g, 100 * share, 100 * HERO_B_ONLY))
        say("  %-6s only A %4d, only B %4d (%.0f%%); damage level %d: %s" % (g, only_a, only_b, 100 * share, len(k), ", ".join("%s %d" % kv for kv in sorted(k.items()))))
    return check


def run():
    """Prints the numbers of the street and its checks (the entry of `dlmap street`). Returns 1 when a check fails."""
    report = check_street(print)
    for f in report.failed:
        print("FAIL:", f)
    print("\n%d checks, %d failed" % (report.total, len(report.failed)))
    return 1 if report.failed else 0
