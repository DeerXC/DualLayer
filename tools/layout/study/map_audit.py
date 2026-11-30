"""map_audit.py - what the town of the model is, in numbers, before it is redesigned (docs/DESIGN.md 7.11 to 7.15): which landmarks are in sight from the places of decision,
how much of the way is a corridor between high walls, how far apart the beats are along each street, and how the houses are spread over the districts. It reads the built
model (a pickle written by state.py), so nothing here changes the town.

    python tools/layout/study/map_audit.py [--state FILE]      prints the tables and writes build/map_audit.json

The numbers of docs/DESIGN.md 7.16 come from it. It needs the built model in a pickle (layout_study.ensure_state makes it, about 5 minutes, the first time).
"""
import json
import math
import pickle
import sys

import numpy as np

import os  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import city_model as cm  # noqa: E402
import layout_study as ls  # noqa: E402

STATE = os.path.join(HERE, "..", "..", "..", "build", "model_state.pkl")
for _i, _a in enumerate(sys.argv):
    if _a == "--state":
        STATE = sys.argv[_i + 1]
ls.ensure_state(STATE)
st = pickle.load(open(STATE, "rb"))
cm.POLYS[:] = st["POLYS"]


def tri_arrays(world, box=None):
    a, b, c = cm._tris(world)
    if box is not None:
        lo, hi = box
        m = ((a >= lo) & (a <= hi)).all(1) | ((b >= lo) & (b <= hi)).all(1) | ((c >= lo) & (c <= hi)).all(1)
        a, b, c = a[m], b[m], c[m]
    return a, b, c


LM_STOP = {"mast lamps": 0.6, "bell tower": 4.0, "clock tower": 3.8, "market hall": 6.0, "water tower": 4.2, "theatre": 1.8, "night bell tower": 3.2, "lighthouse": 3.0}   # how far short of its centre a ray may stop: the radius of the thing


def first_hit(tris, o, t, stop=0.6):
    """Distance to the first solid triangle between o and t, or None when the way is clear to within `stop` metres of t."""
    a, b, c = tris
    o = np.asarray(o, float)
    d = np.asarray(t, float) - o
    length = float(np.linalg.norm(d))
    d = d / length
    e1, e2 = b - a, c - a
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = o - a
    u = inv * (s * h).sum(1)
    q = np.cross(s, e1)
    v = inv * (q * d).sum(1)
    tt = inv * (e2 * q).sum(1)
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.05) & (tt < length - stop)
    return float(tt[hit].min()) if hit.any() else None


def gy(x, z):
    return float(cm.ground(x, z))


# ---- the landmarks: where they stand and which points of them are looked at (the same in A and B unless said) ----
def landmarks():
    L = {}
    mx, mz = cm.MAST_XZ
    L["mast lamps"] = [(mx + dx, cm.LAMP_Y - 0.6 * cm.LAMP_SIZE - 0.3, cm.LAMP_Z) for dx in (-cm.LAMP_DX, 0.0, cm.LAMP_DX)]
    tx, tz = cm.TOWER
    L["bell tower"] = [(tx, cm.ROCK_Y + 24.0, tz + 5.5)]
    L["clock tower"] = [(-38.0, gy(-38.0, 14.45) + 15.0, 14.45), (-38.0, gy(-38.0, 14.45) + 27.0, 14.45)]
    L["market hall"] = [(-62.0, gy(-62.0, 18.0) + 11.0, 18.0), (-62.0, gy(-62.0, 18.0) + 15.5, 18.0)]
    L["water tower"] = [(84.0, gy(84.0, 26.0) + 12.0, 26.0), (84.0, gy(84.0, 26.0) + 20.0, 26.0)]
    L["theatre"] = [(0.0, cm.THEATRE_Y + 8.0, cm.THEATRE[1] - 9.0), (0.0, cm.THEATRE_Y + 8.5, cm.THEATRE[1] + 14.0)]
    L["night bell tower"] = [(16.0, cm.GRAVE_Y + 12.0, cm.GRAVE_Z0 + 10.0), (16.0, cm.GRAVE_Y + 17.0, cm.GRAVE_Z0 + 10.0)]
    L["lighthouse"] = [(-86.0, gy(-86.0, -88.0) + 18.0, -88.0), (-86.0, gy(-86.0, -88.0) + 22.0, -88.0)]
    return L


STATIONS = [
    ("the first frame", 14.0, -72.0, None),
    ("top of the sea stair", -1.0, -56.0, None),
    ("the fish market (hub)", -4.0, -36.2, None),
    ("foot of the market stairs", -50.0, -35.0, None),
    ("the market", -46.0, -7.0, None),
    ("the west bastion", -27.0, 0.0, cm.ROCK_Y),
    ("the plaza of the rock", 0.0, -8.0, cm.ROCK_Y),
    ("the east stair", 38.0, -8.0, None),
    ("the top lock", 76.0, 18.0, None),
    ("the upper street", 34.0, 52.0, None),
    ("the theatre top row", 0.0, 52.0, cm.THEATRE_Y + 8.1),
]


def sight(world, box):
    tris = tri_arrays(world, box)
    L = landmarks()
    out = {}
    for name, x, z, yy in STATIONS:
        y = (yy if yy is not None else gy(x, z)) + 1.7
        seen = []
        for lname, pts in L.items():
            best = None
            for p in pts:
                d = first_hit(tris, (x, y, z), p, LM_STOP[lname])
                if d is None:
                    best = 1
                    break
            if best:
                seen.append(lname)
        out[name] = seen
    return out


def corridor_index(tris, street):
    """Along a street, every 3 m: the free length to the side (left and right, at the height of the eye) and the share of the sky that is open at 40 degrees up."""
    c, w, kind = cm.STREET[street]
    d = cm.lengths(c)
    rows = []
    for s in np.arange(1.5, d[-1] - 1.0, 3.0):
        p, v = cm.at(c, s / d[-1])
        n = np.array([-v[1], v[0]])
        y = float(cm.street_y_at(street, s)) + 1.7
        lat = []
        for sg in (-1, 1):
            t = (p[0] + n[0] * sg * 30.0, y, p[1] + n[1] * sg * 30.0)
            h = first_hit(tris, (p[0], y, p[1]), t, 0.0)
            lat.append(30.0 if h is None else h)
        up = 0
        for sg in (-1, 1):
            dirv = np.array([n[0] * sg * math.cos(math.radians(40)), math.sin(math.radians(40)), n[1] * sg * math.cos(math.radians(40))])
            t = (p[0] + dirv[0] * 40, y + dirv[1] * 40, p[1] + dirv[2] * 40)
            up += 0 if first_hit(tris, (p[0], y, p[1]), t, 0.0) is not None else 1
        rows.append((float(s), min(lat), max(lat), up / 2.0))
    return rows


def main():
    res = {}
    box = (np.array([-120.0, -30.0, -120.0]), np.array([130.0, 90.0, 110.0]))
    for world in ("A", "B"):
        res["sight_" + world] = sight(world, box)
    print("what is in sight from each place of decision (of 8 landmarks):")
    for name, x, z, yy in STATIONS:
        a, b = res["sight_A"][name], res["sight_B"][name]
        print("  %-28s A %d: %-78s B %d" % (name, len(a), ", ".join(a), len(b)))

    # corridors: the streets that the model closes between high walls
    print("\nthe streets of the main way, by how enclosed they are (a sample every 3 m, at the height of the eye):")
    tris = tri_arrays("A", (np.array([-110.0, -30.0, -90.0]), np.array([100.0, 90.0, 100.0])))
    rows_all = {}
    for street in ("sea stair", "lower street", "market stairs", "market street", "east stair", "upper street", "cliff stair", "cooper lane", "garden lane"):
        rows = corridor_index(tris, street)
        w = cm.STREET[street][1]
        shut = [r for r in rows if r[2] < w / 2 + 2.5]         # both sides within 2.5 m of the edge of the street: walls on both sides
        runs, cur = [], 0.0
        for r in rows:
            if r[2] < w / 2 + 2.5:
                cur += 3.0
            else:
                if cur:
                    runs.append(cur)
                cur = 0.0
        if cur:
            runs.append(cur)
        rows_all[street] = dict(length=float(cm.lengths(cm.STREET[street][0])[-1]), width=w, shut_share=len(shut) / max(len(rows), 1), longest_run=max(runs) if runs else 0.0,
                                open_sky=float(np.mean([r[3] for r in rows])))
        print("  %-14s %5.0f m long, %.1f m wide, walls on both sides for %3.0f%% of it, the longest run %4.0f m, %2.0f%% of the sky at 40 degrees open" % (
            street, rows_all[street]["length"], w, 100 * rows_all[street]["shut_share"], rows_all[street]["longest_run"], 100 * rows_all[street]["open_sky"]))
    res["corridors"] = rows_all

    # beats: along each street, how far apart are the things that are worth a stop
    beats = []
    for name, handle, boxes, verb in st["THINGS"]:         # the things are filled in when the model is built, so they come from the pickle and not from the module
        beats.append((name, handle[0], handle[2]))
    for R in st["ROOMS"]:
        beats.append(("room " + R["name"], float(R["door"][0]), float(R["door"][1])))
    for name, x, y, z, r in st["OVERLOOKS"]:
        beats.append(("view " + name, x, z))
    for name in ("lower court",):
        c = cm.STREET[name][0]
        beats.append((name, float(c[-1][0]), float(c[-1][1])))
    beats.append(("fish market", cm.FISH[0], cm.FISH[1]))
    print("\nbeats near each street (a thing, a room, a view or a court within 12 m of its line), and the longest stretch without one (7.11, R2: 50 m is a bug):")
    gaps_all = {}
    for name, (c, w, kind) in cm.STREET.items():
        d = cm.lengths(c)
        pos = []
        for bn, bx, bz in beats:
            dist, i = cm.distance_to(c, bx, bz)
            if float(dist) < 12.0:
                pos.append(float(d[min(int(i), len(d) - 1)]))
        pos = sorted(pos)
        marks = [0.0] + pos + [float(d[-1])]
        gap = max(b - a for a, b in zip(marks[:-1], marks[1:]))
        gaps_all[name] = dict(length=float(d[-1]), beats=len(pos), longest_gap=float(gap))
    over = {k: v for k, v in gaps_all.items() if v["longest_gap"] > 50.0}
    tot = sum(v["length"] for v in gaps_all.values())
    print("  %d streets, %.0f m; %d of them have a stretch over 50 m with no beat: %s" % (len(gaps_all), tot, len(over), ", ".join("%s %.0f m" % (k, v["longest_gap"]) for k, v in sorted(over.items(), key=lambda kv: -kv[1]["longest_gap"]))))
    res["beats"] = gaps_all

    # houses by district
    print("\nthe houses of the model (a footprint each) by district:")
    zones = [("harbour and lower town", lambda x, z: z < -25.0), ("west: market and garden terraces", lambda x, z: x < -28.0 and -25.0 <= z < 52.0),
             ("centre: the rock", lambda x, z: math.hypot(x, z) < 26.0), ("east: the locks", lambda x, z: x > 28.0 and z < 40.0), ("north: upper town and cliff", lambda x, z: z >= 40.0 or (x > -28 and z > 26))]
    counts = {}
    for h in st["HOUSES"]:
        x = sum(q[0] for q in h) / len(h)
        z = sum(q[1] for q in h) / len(h)
        for zn, fn in zones:
            if fn(x, z):
                counts[zn] = counts.get(zn, 0) + 1
                break
        else:
            counts["other"] = counts.get("other", 0) + 1
    for k, v in counts.items():
        print("  %-36s %3d" % (k, v))
    res["houses"] = counts
    res["houses_total"] = len(st["HOUSES"])
    print("  total %d footprints; 'houses' also counts the rooms (10), the chapel and the court" % len(st["HOUSES"]))
    os.makedirs(os.path.join(HERE, "..", "..", "..", "build"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "..", "..", "..", "build", "map_audit.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
