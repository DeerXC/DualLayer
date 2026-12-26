"""The plan's numbers the houses of the courts stand on, copied from the town as built: what the generator computes (lots.court_houses, lots.stall_houses,
houses.wall_foot) rather than reads from data. tools/map/tests/test_art.py checks each copy against the plan, so a change to the plan that moves a house fails
there before the art drifts from it.

Each house in the frame of its front, as in art/houses/plan.py: the middle of its front wall (x, y), the turn of the frame (v goes into the house), its width along the
front and its depth; `foot` the wall's foot, `pad` its ground floor, the court; `least` the lowest eave out of reach of the walkable ground beside the house. Heights in
metres over the sea. The eave a house asks for, its roof and its chimney are data of the plan already (tools/map/island/directions.py), so houses() works them out by the same maths.
"""
from island import directions, spec

FRAMES = dict(
    sayo=dict(front=(25.939, 10.630), turn=0.66323, w=5.400, d=5.000, foot=12.900, pad=13.200, least=22.049),
    ana=dict(front=(32.638, 11.325), turn=-0.13963, w=6.000, d=5.200, foot=12.900, pad=13.200, least=19.269),
    stall_w=dict(front=(26.334, 2.931), turn=2.94610, w=3.500, d=6.000, foot=8.000, pad=13.200, least=15.661),
    stall_e=dict(front=(32.366, 1.736), turn=2.94610, w=2.400, d=6.000, foot=8.855, pad=13.200, least=15.400),
    aji=dict(front=(-11.806, -4.174), turn=1.50098, w=5.200, d=5.000, foot=8.742, pad=11.500, least=21.564),
    buri=dict(front=(-8.260, -0.944), turn=-0.24435, w=5.000, d=3.800, foot=11.055, pad=11.500, least=18.091),
    iwa=dict(front=(-36.883, -8.137), turn=0.62832, w=5.000, d=3.800, foot=13.463, pad=13.800, least=26.123),
    masu=dict(front=(-38.823, -13.266), turn=1.71042, w=5.000, d=4.800, foot=6.184, pad=13.800, least=16.000),
    tobi=dict(front=(-20.100, 41.400), turn=1.57080, w=4.800, d=4.600, foot=6.866, pad=13.600, least=18.724),
    hamo=dict(front=(-10.774, 42.203), turn=0.05236, w=6.400, d=4.800, foot=8.221, pad=13.600, least=15.800),
    shira=dict(front=(15.183, 39.036), turn=-0.17453, w=6.000, d=4.800, foot=7.002, pad=13.200, least=15.400),
)


def houses():
    """{tag: its row}, with the keys of art/houses/plan.py, and `low`, the side of a lean roof's eave, and `pitch`. `ridge` is the top of the roof (a flat one's is its eave)."""
    out, clear = {}, spec.ROOF_CLEAR
    for tag, f in FRAMES.items():
        n = directions.numbers(tag, f["w"], f["d"])
        eave = f["pad"] + n["eave"]
        if f["least"] - clear["margin"] - clear["below"] < eave < f["least"]:      # lots.clear_roofs: raised out of reach, or far enough under the ground beside it
            eave = f["least"]
        c = n["chimney"]
        out[tag] = dict(f, eave=eave, roof=n["roof"], along=n["along"], low=n["low"], over=n["over"], pitch=n["pitch"], ridge=eave + (0.0 if n["roof"] == "flat" else n["rise"]),
                        storeys=max(1, round(n["eave"] / spec.HOUSE["storey"])), chimney=c and dict(u=c["u"], v=c["v"], side=c["side"], top=eave + n["rise"] + c["up"]))
    return out
