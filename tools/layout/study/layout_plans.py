"""layout_plans.py - the three plans of the map study (docs/DESIGN.md 7.16). Each is data (terraces are fixed by layout_study.py): the squares, the streets, the stairs, the lots
placed by hand, the places from which a landmark must be seen, the graph of the ways and the main way as a line. layout_study.populate() makes the rest of the lots.

    V1  The trident square     right behind the gate a square, and from it three ways at once: a stair on the axis to the fish market and the rim of the gorge, a lane west, a lane east
    V2  The spine and its courts   one lane from a small court behind the gate, climbing in a zigzag by two courts to the fish market: each court shows one more landmark
    V3  The yard and the grand stair   behind the gate a walled yard and one broad stair to a long upper square on the second terrace, which looks both ways (the sea, the tower)
"""
import math

import numpy as np

import layout_study as ls
from layout_study import (BOX, T1Y, T2Y, T3Y, Z_T12, Z_T23, Z_WALL, make_lot, terrace_y)
import city_model as cm


def rect_poly(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def new_plan(name, title):
    return dict(name=name, title=title, squares=[], streets={}, street_lines={}, stairs=[], boxes=[], lots=[], fronts=[], stations={}, reserved=[], edges=[], route=[], beats=[],
                cameras={}, notes=[], dropped=0)


def street(plan, name, pts, w, zone, fronts=True, sides=(1, -1), floors=(2, 3), d=None, tall=0.35, cls="standard", lift=None, organic=None, wr=None):
    plan["streets"][name] = dict(pts=[tuple(p) for p in pts], w=w, zone=zone)
    line = cm.spline([tuple(p) for p in pts], 1.0) if len(pts) > 2 else np.array(pts, float)
    plan["streets"][name]["pts"] = [tuple(p) for p in line]
    plan["street_lines"][name] = (np.asarray(line, float), w / 2.0)
    mid, vmid = cm.at(np.asarray(line, float), 0.5)
    left = np.array([-vmid[1], vmid[0]])
    want = {"N": (0.0, 1.0), "S": (0.0, -1.0), "E": (1.0, 0.0), "W": (-1.0, 0.0)}
    sides = tuple((1 if float(np.dot(left, want[s])) > 0 else -1) if isinstance(s, str) else s for s in sides)
    if fronts:
        for k, sd in enumerate(sides):
            plan["fronts"].append(dict(line=line, side=sd, off=w / 2.0 + 0.35, zone=zone, seed=len(plan["fronts"]) + 11, floors=floors, d=d or ((7.0, 9.0) if zone == "T1" else (5.0, 6.0)),
                                       tall=tall, tag=name, street=name, cls=cls, organic=organic, w=wr or (5.4, 7.6)))


def stair(plan, name, a, b, w, y0, y1):
    plan["stairs"].append(dict(name=name, a=a, b=b, w=w, y0=y0, y1=y1))


def sea_front(plan, x0, x1, d, floors=(3, 3), seed=3, organic=None, wr=(5.4, 7.8)):
    """The row of lots along the quay face of the sea front, from x0 to x1 (the gate and its towers are left out)."""
    line = np.array([(BOX[0], ls.Z_FRONT), (BOX[2], ls.Z_FRONT)], float)
    skip = [(-6.8 - BOX[0], 6.8 - BOX[0])]
    plan["fronts"].append(dict(line=line, side=1, off=0.0, zone="SEA", seed=seed, floors=floors, d=d, tall=0.55, tag="sea front", street=None, cls="standard",
                               start=x0 - BOX[0], end=x1 - BOX[0], skip=skip, gap=0.1, w=wr, organic=organic))


ls.ZONES["SEA"] = (ls.Z_FRONT - 0.05, -43.5)


def common(plan, sea_rows, organic=None):
    """What every plan has: the apron of the quay, the sea wall's gate (two towers, a lintel, a ramp and a short stair) and the rows of the sea front."""
    plan["boxes"].append(dict(x0=BOX[0], x1=BOX[2], y0=-10.0, y1=-6.2, z0=-66.0, z1=ls.Z_FRONT, mat="terrace"))
    plan["boxes"].append(dict(x0=-6.5, x1=-2.5, y0=-6.6, y1=6.5, z0=-64.2, z1=-59.8, mat="tower"))
    plan["boxes"].append(dict(x0=2.5, x1=6.5, y0=-6.6, y1=6.5, z0=-64.2, z1=-59.8, mat="tower"))
    plan["boxes"].append(dict(x0=-2.5, x1=2.5, y0=1.6, y1=6.5, z0=-64.2, z1=-59.8, mat="tower"))
    stair(plan, "sea stair", (3.0, -70.0), (0.0, -64.4), 3.2, QUAY_Y, -4.4)
    stair(plan, "gate stair", (0.0, -64.2), (0.0, -57.4), 4.6, -4.4, T1Y)
    plan["street_lines"]["gate"] = (np.array([(0.0, -64.2), (0.0, -57.0)]), 2.6)
    for (x0, x1, d, fl, sd) in sea_rows:
        sea_front(plan, x0, x1, d, fl, sd, organic=organic, wr=(4.8, 9.0) if organic else (5.4, 7.8))


QUAY_Y = -6.2
ROWS = [(-50.0, -28.0, (12.5, 13.5), (2, 2), 3), (-28.0, -6.8, (7.0, 7.0), (3, 3), 4), (6.8, 28.0, (7.0, 7.0), (3, 3), 5), (28.0, 44.0, (12.5, 13.5), (2, 2), 6)]    # the rows of the sea front: x0, x1, depth, floors, seed


def reserve(plan, station, name, points):
    """A landmark that must be seen from a place: the highest of its points, as a line from the eye."""
    plan["reserved"].append(dict(station=station, name=name))


def upper_town(p, hub_x0, hub_x1, with_hub_square=True):
    """What every plan has on terrace 2: the long street of the upper town along the foot of the rim (a lane to the west and a lane to the east from the fish market, a row of houses on
    its south side), the stair from the fish market to the rim of the gorge and the rim itself. The plans differ in the first 60 m, from the gate to terrace 2, and not here."""
    if with_hub_square:
        p["squares"].append(dict(name="P1", poly=rect_poly(hub_x0, hub_x1, -42.4, -34.3), y=T2Y))
        p["boxes"].append(dict(x0=-1.2, x1=1.2, y0=T2Y, y1=T2Y + 0.9, z0=-39.4, z1=-37.0, mat="parapet"))
    stair(p, "rim stair", (0.0, -34.3), (0.0, Z_T23 + 0.05), 5.0, T2Y, T3Y)
    street(p, "W terrace lane", [(hub_x0, -35.4), (-20.0, -35.0), (-30.0, -35.0), (-40.0, -35.3), (-50.0, -35.5)], 3.2, "T2", sides=("S",), d=(4.4, 5.1))
    street(p, "E terrace lane", [(hub_x1, -35.4), (20.0, -35.0), (30.0, -35.2), (40.0, -34.6), (45.0, -34.0)], 3.2, "T2", sides=("S",), d=(4.4, 5.1))
    rim(p)


def v1():
    p = new_plan("V1", "The trident square")
    common(p, ROWS)
    p["squares"].append(dict(name="S1", poly=rect_poly(-13.0, 13.0, -57.0, -47.9), y=T1Y))
    p["boxes"].append(dict(x0=-1.2, x1=1.2, y0=T1Y, y1=T1Y + 0.9, z0=-54.2, z1=-51.8, mat="parapet"))
    stair(p, "grand axis stair", (0.0, -47.9), (0.0, Z_T12 + 0.05), 6.0, T1Y, T2Y)
    street(p, "W lane", [(-13.0, -48.6), (-22.0, -48.2), (-30.0, -48.0)], 3.2, "T1", sides=("S",), d=(5.0, 6.8))
    stair(p, "W stair", (-30.0, -48.0), (-30.0, Z_T12 + 0.05), 3.2, T1Y, T2Y)
    street(p, "W connector", [(-30.0, -42.5), (-30.0, -36.2)], 2.8, "T2", fronts=False)
    street(p, "E lane", [(13.0, -48.6), (22.0, -48.2), (30.0, -48.0)], 3.2, "T1", sides=("S",), d=(5.0, 6.8))
    stair(p, "E stair", (30.0, -48.0), (30.0, Z_T12 + 0.05), 3.2, T1Y, T2Y)
    street(p, "E connector", [(30.0, -42.5), (30.0, -36.2)], 2.8, "T2", fronts=False)
    upper_town(p, -10.0, 10.0)
    p["lots"].append(make_lot(19.6, -53.7, 12.4, 6.6, 0.0, T1Y, 3, "gable", 3.0, tag="customs house", cls="hero"))
    p["lots"].append(make_lot(-19.6, -53.7, 12.4, 6.6, 0.0, T1Y, 3, "gable", 2.6, tag="chandlery", cls="hero"))
    p["edges"] = [("Q", "G", [(8.0, -73.0), (0.0, -64.2)]), ("G", "S1", [(0.0, -64.2), (0.0, -57.0), (0.0, -52.0)]), ("S1", "P1", [(0.0, -52.0), (0.0, -47.9), (0.0, -43.0), (0.0, -38.0)]),
                  ("P1", "R", [(0.0, -38.0), (0.0, -34.3), (0.0, -29.4), (0.0, -27.9)]),
                  ("S1", "W1", [(0.0, -52.0), (-13.0, -48.6), (-30.0, -48.0)]), ("W1", "W2", [(-30.0, -48.0), (-30.0, -43.0), (-30.0, -36.2)]),
                  ("W2", "MS", [(-30.0, -36.2), (-30.0, -35.0), (-40.0, -35.3), (-50.0, -35.5)]), ("P1", "W2", [(0.0, -38.0), (-10.0, -35.4), (-20.0, -35.0), (-30.0, -35.0)]),
                  ("S1", "E1", [(0.0, -52.0), (13.0, -48.6), (30.0, -48.0)]), ("E1", "E2", [(30.0, -48.0), (30.0, -43.0), (30.0, -36.2)]),
                  ("E2", "EN", [(30.0, -36.2), (30.0, -35.2), (40.0, -34.6), (45.0, -34.0)]), ("P1", "E2", [(0.0, -38.0), (10.0, -35.4), (20.0, -35.0), (30.0, -35.2)])]
    p["route"] = [(8.0, -73.0, QUAY_Y), (0.0, -64.2, -4.4), (0.0, -57.0, T1Y), (0.0, -52.0, T1Y), (0.0, -47.9, T1Y), (0.0, -43.0, T2Y), (0.0, -38.0, T2Y), (0.0, -34.3, T2Y), (0.0, -29.4, T3Y), (0.0, -27.9, T3Y)]
    p["route_W"] = [(0.0, -52.0, T1Y), (-13.0, -48.6, T1Y), (-30.0, -48.0, T1Y), (-30.0, -43.0, T2Y), (-30.0, -36.2, T2Y), (-30.0, -35.0, T2Y), (-40.0, -35.3, T2Y), (-50.0, -35.5, T2Y)]
    p["route_E"] = [(0.0, -52.0, T1Y), (13.0, -48.6, T1Y), (30.0, -48.0, T1Y), (30.0, -43.0, T2Y), (30.0, -36.2, T2Y), (30.0, -35.2, T2Y), (40.0, -34.6, T2Y), (45.0, -34.0, T2Y)]
    p["beats"] = [("the gate", 0, -62), ("the fountain of the square", 0, -53), ("the customs house", 19.6, -53.7), ("the chandlery", -19.6, -53.7), ("the stair on the axis", 0, -45), ("the fish market", 0, -38),
                  ("the rim belvedere", 0, -28), ("the west stair", -30, -45), ("the east stair", 30, -45), ("the upper town street, west", -20, -35), ("the upper town street, east", 20, -35),
                  ("the foot of the market stairs", -50, -35.5), ("the east end", 45, -34)]
    p["stations"] = {"after the gate (the square)": (0.0, T1Y, -55.5), "the fish market": (0.0, T2Y, -38.0), "the rim belvedere": (0.0, T3Y, -27.9)}
    p["hub"] = "the square"
    p["cameras"] = {"gate": ((0.0, T1Y + 1.7, -56.4), (0.0, 12.0, -34.0), 70.0), "hub": ((0.0, T2Y + 1.7, -42.0), (0.0, 12.0, -22.0), 70.0)}
    p["sight"] = {"after the gate (the square)": ["mast lamps", "bell tower", "clock tower", "water tower"],
                  "the fish market": ["mast lamps", "bell tower", "clock tower", "water tower"]}
    return p


def rim(plan):
    plan["squares"].append(dict(name="rim", poly=rect_poly(-14.0, 14.0, Z_T23 + 0.1, -26.1), y=T3Y))
    plan["boxes"].append(dict(x0=-14.0, x1=14.0, y0=T3Y, y1=T3Y + 1.1, z0=-26.3, z1=-26.0, mat="parapet"))


def v2():
    p = new_plan("V2", "The spine and its courts")
    common(p, ROWS)
    p["squares"].append(dict(name="C1", poly=rect_poly(-6.5, 6.5, -57.0, -50.6), y=T1Y))
    p["squares"].append(dict(name="C2", poly=rect_poly(-37.0, -26.0, -57.0, -49.0), y=T1Y))
    p["squares"].append(dict(name="Y", poly=rect_poly(8.5, 20.0, -57.0, -48.4), y=T1Y))
    p["boxes"].append(dict(x0=-32.5, x1=-30.5, y0=T1Y, y1=T1Y + 0.9, z0=-53.8, z1=-51.8, mat="parapet"))
    street(p, "spine 1", [(-6.5, -53.8), (-17.0, -54.2), (-26.0, -52.8)], 3.2, "T1", sides=("S",), d=(5.0, 6.8))
    stair(p, "spine stair", (-31.5, -49.0), (-31.5, Z_T12 + 0.05), 3.2, T1Y, T2Y)
    street(p, "spine connector", [(-31.5, -42.5), (-31.5, -36.2)], 2.8, "T2", fronts=False)
    street(p, "W lane", [(-37.0, -52.5), (-43.0, -50.2), (-46.5, -48.4)], 3.0, "T1", sides=("S",), d=(5.0, 6.8))
    stair(p, "W stair", (-46.5, -48.4), (-46.5, Z_T12 + 0.05), 3.0, T1Y, T2Y)
    street(p, "W connector", [(-46.5, -42.5), (-47.5, -39.0), (-48.5, -36.4)], 2.8, "T2", fronts=False)
    street(p, "yard lane", [(6.5, -53.8), (8.5, -53.8)], 3.0, "T1", fronts=False)
    upper_town(p, -10.0, 10.0)
    p["lots"].append(make_lot(26.6, -52.8, 12.6, 8.2, 0.0, T1Y, 3, "gable", 3.0, tag="customs house", cls="hero"))
    p["lots"].append(make_lot(-18.5, -49.3, 8.5, 4.6, 0.0, T1Y, 2, "gable", 2.0, tag="harbour master", cls="hero"))
    p["edges"] = [("Q", "G", [(8.0, -73.0), (0.0, -64.2)]), ("G", "C1", [(0.0, -64.2), (0.0, -57.0), (0.0, -54.0)]), ("C1", "C2", [(0.0, -54.0), (-6.5, -53.8), (-17.0, -54.2), (-26.0, -52.8), (-31.5, -52.0)]),
                  ("C2", "J", [(-31.5, -52.0), (-31.5, -49.0), (-31.5, -43.0), (-31.5, -36.2)]), ("J", "P1", [(-31.5, -36.2), (-31.5, -35.0), (-20.0, -35.0), (-10.0, -35.4), (0.0, -38.0)]),
                  ("P1", "R", [(0.0, -38.0), (0.0, -34.3), (0.0, -29.4), (0.0, -27.9)]), ("C2", "W1", [(-31.5, -52.0), (-37.0, -52.5), (-43.0, -50.2), (-46.5, -48.4)]),
                  ("W1", "MS", [(-46.5, -48.4), (-46.5, -43.0), (-48.5, -36.4), (-50.0, -35.5)]), ("J", "MS", [(-31.5, -35.0), (-40.0, -35.3), (-50.0, -35.5)]),
                  ("P1", "EN", [(0.0, -38.0), (10.0, -35.4), (20.0, -35.0), (30.0, -35.2), (40.0, -34.6), (45.0, -34.0)]), ("C1", "Y", [(0.0, -54.0), (6.5, -53.8), (8.5, -53.8), (14.0, -53.0)])]
    p["route"] = [(8.0, -73.0, QUAY_Y), (0.0, -64.2, -4.4), (0.0, -57.0, T1Y), (0.0, -54.0, T1Y), (-6.5, -53.8, T1Y), (-17.0, -54.2, T1Y), (-26.0, -52.8, T1Y), (-31.5, -52.0, T1Y), (-31.5, -49.0, T1Y),
                  (-31.5, -43.0, T2Y), (-31.5, -36.2, T2Y), (-31.5, -35.0, T2Y), (-20.0, -35.0, T2Y), (-10.0, -35.4, T2Y), (0.0, -38.0, T2Y), (0.0, -34.3, T2Y), (0.0, -29.4, T3Y), (0.0, -27.9, T3Y)]
    p["route_W"] = [(-31.5, -52.0, T1Y), (-37.0, -52.5, T1Y), (-43.0, -50.2, T1Y), (-46.5, -48.4, T1Y), (-46.5, -43.0, T2Y), (-48.5, -36.4, T2Y), (-50.0, -35.5, T2Y)]
    p["route_E"] = [(0.0, -38.0, T2Y), (10.0, -35.4, T2Y), (20.0, -35.0, T2Y), (30.0, -35.2, T2Y), (40.0, -34.6, T2Y), (45.0, -34.0, T2Y)]
    p["beats"] = [("the gate", 0, -62), ("the first court", 0, -54), ("the customs yard", 14, -53), ("the second court (the well)", -31.5, -52.5), ("the stair of the spine", -31.5, -46), ("the upper town street", -20, -35),
                  ("the fish market", 0, -38), ("the rim belvedere", 0, -28), ("the west stair", -46.5, -45), ("the foot of the market stairs", -50, -35.5), ("the east end", 45, -34)]
    p["stations"] = {"after the gate (the first court)": (0.0, T1Y, -55.0), "the second court": (-31.5, T1Y, -52.0), "the fish market": (0.0, T2Y, -38.0), "the rim belvedere": (0.0, T3Y, -27.9)}
    p["hub"] = "the fish market"
    p["cameras"] = {"gate": ((0.0, T1Y + 1.7, -56.4), (-8.0, 12.0, -34.0), 70.0), "court2": ((-31.5, T1Y + 1.7, -50.5), (-34.0, 22.0, -20.0), 70.0), "hub": ((-8.5, T2Y + 1.7, -39.0), (5.0, 12.0, -26.0), 70.0)}
    p["sight"] = {"after the gate (the first court)": ["mast lamps", "bell tower"], "the second court": ["mast lamps", "bell tower", "clock tower"],
                  "the fish market": ["mast lamps", "bell tower", "clock tower", "water tower"]}
    return p


def v3():
    p = new_plan("V3", "The yard and the grand stair")
    common(p, ROWS)
    p["squares"].append(dict(name="Y", poly=rect_poly(-13.0, 13.0, -57.0, -47.9), y=T1Y))
    stair(p, "grand stair", (0.0, -47.9), (0.0, Z_T12 + 0.05), 12.0, T1Y, T2Y)
    p["squares"].append(dict(name="H", poly=rect_poly(-19.0, 19.0, -42.4, -34.3), y=T2Y))
    for sx in (-1, 1):                                                      # the balustrade on the edge of terrace 2, over the yard: the view of the sea and of the harbour
        p["boxes"].append(dict(x0=min(sx * 6.5, sx * 19.0), x1=max(sx * 6.5, sx * 19.0), y0=T2Y, y1=T2Y + 1.0, z0=Z_T12 + 0.1, z1=Z_T12 + 0.4, mat="parapet"))
    upper_town(p, -19.0, 19.0, with_hub_square=False)
    p["boxes"].append(dict(x0=-1.2, x1=1.2, y0=T2Y, y1=T2Y + 0.9, z0=-39.4, z1=-37.0, mat="parapet"))
    p["lots"].append(make_lot(19.8, -52.6, 12.8, 8.0, 0.0, T1Y, 3, "gable", 3.0, tag="customs house", cls="hero"))
    p["lots"].append(make_lot(-19.8, -52.6, 12.8, 8.0, 0.0, T1Y, 2, "gable", 2.6, tag="harbour master", cls="hero"))
    p["edges"] = [("Q", "G", [(8.0, -73.0), (0.0, -64.2)]), ("G", "Y", [(0.0, -64.2), (0.0, -57.0), (0.0, -52.0)]), ("Y", "H", [(0.0, -52.0), (0.0, -47.9), (0.0, -43.0), (0.0, -38.0)]),
                  ("H", "R", [(0.0, -38.0), (0.0, -34.3), (0.0, -29.4), (0.0, -27.9)]), ("H", "MS", [(0.0, -38.0), (-19.0, -35.4), (-30.0, -35.0), (-40.0, -35.3), (-50.0, -35.5)]),
                  ("H", "EN", [(0.0, -38.0), (19.0, -35.4), (30.0, -35.2), (40.0, -34.6), (45.0, -34.0)])]
    p["route"] = [(8.0, -73.0, QUAY_Y), (0.0, -64.2, -4.4), (0.0, -57.0, T1Y), (0.0, -52.0, T1Y), (0.0, -47.9, T1Y), (0.0, -43.0, T2Y), (0.0, -38.0, T2Y), (0.0, -34.3, T2Y), (0.0, -29.4, T3Y), (0.0, -27.9, T3Y)]
    p["route_W"] = [(0.0, -38.0, T2Y), (-19.0, -35.4, T2Y), (-30.0, -35.0, T2Y), (-40.0, -35.3, T2Y), (-50.0, -35.5, T2Y)]
    p["route_E"] = [(0.0, -38.0, T2Y), (19.0, -35.4, T2Y), (30.0, -35.2, T2Y), (40.0, -34.6, T2Y), (45.0, -34.0, T2Y)]
    p["beats"] = [("the gate", 0, -62), ("the customs house", 19.8, -52.6), ("the harbour master", -19.8, -52.6), ("the yard", 0, -52), ("the grand stair", 0, -45), ("the balustrade over the yard", -12, -42),
                  ("the fish market", 0, -38), ("the rim belvedere", 0, -28), ("the upper town street, west", -30, -35), ("the upper town street, east", 30, -35), ("the foot of the market stairs", -50, -35.5),
                  ("the east end", 45, -34)]
    p["stations"] = {"after the gate (the yard)": (0.0, T1Y, -55.0), "the top of the grand stair": (0.0, T2Y, -42.6), "the rim belvedere": (0.0, T3Y, -27.9)}
    p["hub"] = "the top of the grand stair"
    p["cameras"] = {"gate": ((0.0, T1Y + 1.7, -56.4), (0.0, 12.0, -34.0), 70.0), "hub": ((0.0, T2Y + 1.7, -42.6), (0.0, 12.0, -22.0), 70.0)}
    p["sight"] = {"after the gate (the yard)": ["mast lamps", "bell tower"], "the top of the grand stair": ["mast lamps", "bell tower", "clock tower", "water tower", "lighthouse"]}
    return p


ORG_T1 = dict(setback=0.9, skew=5.0, wide=0.12, yard=1.2, yard_p=0.14, hip=0.25, gable_end=0.30)
ORG_T2 = dict(setback=0.5, skew=4.0, wide=0.10, yard=1.0, yard_p=0.12, hip=0.25, gable_end=0.30)
ORG_SEA = dict(setback=1.2, skew=1.2, wide=0.18, yard=0.0, yard_p=0.0, hip=0.0, gable_end=0.25)
ROWS_G = [(-50.0, -28.0, (11.5, 13.0), (2, 3), 13), (-28.0, -6.8, (5.4, 6.2), (2, 3), 14), (6.8, 28.0, (5.4, 6.2), (2, 3), 15), (28.0, 44.0, (11.5, 13.0), (2, 3), 16)]


def v1g():
    """V1 grown: the same ways (the stair on the axis, a lane and a stair west, a lane and a stair east, the street of the upper town, the rim) and the same promises (the four lures from the
    square and from the fish market), but laid out as a place that grew: the squares are not rectangles, the lanes bend, the two side stairs stand where the ground asks (not at the same
    distance from the axis), the houses have uneven widths, depths and set-backs, some are turned a little, some show their gable to the street, some have a tent roof, and there are yards."""
    p = new_plan("V1G", "The trident square, grown")
    p["first"], p["hubnode"], p["hubkey"] = "S1", "P1", "the fish market"
    common(p, ROWS_G, organic=ORG_SEA)
    WX, EX = -27.0, 33.0
    p["squares"].append(dict(name="S1", poly=[(-13.0, -57.0), (12.5, -57.0), (13.6, -53.0), (12.0, -49.6), (8.0, -47.9), (-6.0, -47.9), (-11.5, -48.8), (-13.4, -52.5)], y=T1Y))
    p["boxes"].append(dict(x0=-1.4, x1=1.0, y0=T1Y, y1=T1Y + 0.9, z0=-54.6, z1=-52.2, mat="parapet"))
    stair(p, "grand axis stair", (0.0, -47.9), (0.0, Z_T12 + 0.05), 6.0, T1Y, T2Y)
    street(p, "W lane", [(-12.6, -48.2), (-18.0, -47.4), (-23.0, -47.8), (WX, -48.4)], 3.0, "T1", sides=("S",), d=(5.0, 6.8), organic=ORG_T1, wr=(4.8, 8.4))
    stair(p, "W stair", (WX, -48.4), (WX, Z_T12 + 0.05), 3.0, T1Y, T2Y)
    street(p, "W connector", [(WX, -42.5), (WX, -36.4)], 2.6, "T2", fronts=False)
    street(p, "E lane", [(12.6, -48.2), (18.5, -47.5), (25.0, -48.0), (EX, -48.4)], 3.0, "T1", sides=("S",), d=(5.0, 6.8), organic=ORG_T1, wr=(4.8, 8.4))
    stair(p, "E stair", (EX, -48.4), (EX, Z_T12 + 0.05), 3.0, T1Y, T2Y)
    street(p, "E connector", [(EX, -42.5), (EX, -36.0)], 2.6, "T2", fronts=False)
    # terrace 2: a fish market that is not a rectangle, the street of the upper town winding along the foot of the rim, the stair to the rim
    p["squares"].append(dict(name="P1", poly=[(-11.0, -42.4), (9.0, -42.4), (11.0, -38.5), (9.0, -34.3), (-8.0, -34.3), (-12.5, -37.8)], y=T2Y))
    p["boxes"].append(dict(x0=-1.2, x1=1.2, y0=T2Y, y1=T2Y + 0.9, z0=-39.4, z1=-37.0, mat="parapet"))
    stair(p, "rim stair", (0.0, -34.3), (0.0, Z_T23 + 0.05), 5.0, T2Y, T3Y)
    wl = [(-11.0, -35.8), (-18.0, -34.7), (WX, -35.9), (-36.0, -34.8), (-44.0, -35.9), (-50.0, -35.2)]
    el = [(11.0, -35.8), (19.0, -34.9), (EX, -35.6), (40.0, -34.4), (45.0, -34.0)]
    street(p, "W terrace lane", wl, 3.0, "T2", sides=("S",), d=(4.4, 5.1), organic=ORG_T2, wr=(4.8, 8.0))
    street(p, "E terrace lane", el, 3.0, "T2", sides=("S",), d=(4.4, 5.1), organic=ORG_T2, wr=(4.8, 8.0))
    rim(p)
    p["lots"].append(make_lot(-18.8, -52.9, 9.8, 6.0, 0.03, T1Y, 3, "gable", 2.4, tag="chandlery", cls="hero"))
    p["lots"].append(make_lot(20.6, -52.9, 13.8, 6.0, -0.02, T1Y, 3, "gable", 3.0, tag="customs house", cls="hero"))
    wmid = (wl[2][0], wl[2][1])
    p["edges"] = [("Q", "G", [(8.0, -73.0), (0.0, -64.2)]), ("G", "S1", [(0.0, -64.2), (0.0, -57.0), (0.0, -52.0)]), ("S1", "P1", [(0.0, -52.0), (0.0, -47.9), (0.0, -43.0), (0.0, -38.0)]),
                  ("P1", "R", [(0.0, -38.0), (0.0, -34.3), (0.0, -29.4), (0.0, -27.9)]),
                  ("S1", "W1", [(0.0, -52.0), (-12.6, -48.2), (-18.0, -47.4), (-23.0, -47.8), (WX, -48.4)]), ("W1", "W2", [(WX, -48.4), (WX, -43.0), (WX, -36.4)]),
                  ("W2", "MS", [(WX, -36.4), (WX, -35.9), (-36.0, -34.8), (-44.0, -35.9), (-50.0, -35.2)]), ("P1", "W2", [(0.0, -38.0), (-11.0, -35.8), (-18.0, -34.7), (WX, -35.9)]),
                  ("S1", "E1", [(0.0, -52.0), (12.6, -48.2), (18.5, -47.5), (25.0, -48.0), (EX, -48.4)]), ("E1", "E2", [(EX, -48.4), (EX, -43.0), (EX, -36.0)]),
                  ("E2", "EN", [(EX, -36.0), (EX, -35.6), (40.0, -34.4), (45.0, -34.0)]), ("P1", "E2", [(0.0, -38.0), (11.0, -35.8), (19.0, -34.9), (EX, -35.6)])]
    p["route"] = [(8.0, -73.0, QUAY_Y), (0.0, -64.2, -4.4), (0.0, -57.0, T1Y), (0.0, -52.0, T1Y), (0.0, -47.9, T1Y), (0.0, -43.0, T2Y), (0.0, -38.0, T2Y), (0.0, -34.3, T2Y), (0.0, -29.4, T3Y), (0.0, -27.9, T3Y)]
    p["route_W"] = [(0.0, -52.0, T1Y), (-12.6, -49.4, T1Y), (-18.0, -50.4, T1Y), (-23.0, -49.0, T1Y), (WX, -48.4, T1Y), (WX, -43.0, T2Y), (WX, -36.4, T2Y), (WX, -35.9, T2Y), (-36.0, -34.8, T2Y), (-44.0, -35.9, T2Y), (-50.0, -35.2, T2Y)]
    p["route_E"] = [(0.0, -52.0, T1Y), (12.6, -49.0, T1Y), (18.5, -49.8, T1Y), (25.0, -48.3, T1Y), (EX, -48.4, T1Y), (EX, -43.0, T2Y), (EX, -36.0, T2Y), (EX, -35.6, T2Y), (40.0, -34.4, T2Y), (45.0, -34.0, T2Y)]
    p["beats"] = [("the gate", 0, -62), ("the fountain of the square", -0.2, -53.4), ("the customs house", 20.6, -52.9), ("the chandlery", -18.8, -52.9), ("the stair on the axis", 0, -45), ("the fish market", 0, -38),
                  ("the rim belvedere", 0, -28), ("the west stair", WX, -45), ("the east stair", EX, -45), ("the upper town street, west", -18, -34.7), ("the upper town street, east", 19, -34.9),
                  ("the foot of the market stairs", -50, -35.2), ("the east end", 45, -34)]
    p["stations"] = {"after the gate (the square)": (0.0, T1Y, -55.5), "the fish market": (0.0, T2Y, -38.0), "the rim belvedere": (0.0, T3Y, -27.9)}
    p["hub"] = "the square"
    p["cameras"] = {"gate": ((0.0, T1Y + 1.7, -56.4), (0.0, 12.0, -34.0), 70.0), "hub": ((0.0, T2Y + 1.7, -42.0), (0.0, 12.0, -22.0), 70.0)}
    p["sight"] = {"after the gate (the square)": ["mast lamps", "bell tower", "clock tower", "water tower"], "the fish market": ["mast lamps", "bell tower", "clock tower", "water tower"]}
    return p


PLANS = {"V1": v1, "V1G": v1g, "V2": v2, "V3": v3}
