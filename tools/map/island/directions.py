"""The numbers of the houses of the five courts (docs/DESIGN.md 7.2): what stops the body and the camera there, and the kind of roof. What is drawn is art/courts.

Each court has a block of its own in HOUSES, with a row for each of its houses. The footprints, the doors' side and the floor are the plan's (land.COURTS, spec.STALL).
Plain numbers and maths only: Blender's Python reads this file too (art/courts/plan.py).
"""
import math

# What a house has when its row does not say. In the frame of the house: u along the front from its middle, v from the face of the front into the house, z over the
# floor of the court. UNITS: metres, degrees.
#   eave      z of the eave; every row gives it. The plan raises an eave that a body could reach from the ground beside the house (lots.clear_roofs) to the lowest that is out
#             of reach (`least` in art/courts/plan.py): one that is under that by less than 5.2 m. Least over the floor: sayo 8.85, ana 6.07, stall_w 2.46, stall_e 2.2,
#             aji 10.06 (or under 4.86), buri 6.59, iwa 12.32 (or under 7.12), masu 2.2, tobi 5.12, hamo 2.2, shira 2.2
#   roof      'gable', 'hip', 'lean' (one slope) or 'flat'
#   along     a gable's ridge: along the front (True) or from the front to the back (False); a hip's runs along its longer side
#   low       the side of a lean roof's low eave: 'front', 'back', 'end0' (u < 0) or 'end1'
#   over      the overhang all round; pitch: the slope of every side of the roof; parapet: the height of a flat roof's
#   chimney   None or dict(u, v, side, up): its middle, its side, its top over the ridge
#   door      u of the door on the front: the grass keeps clear of it
#   plinth    the generator draws its stone plinth round the foot, 0.12 m out and up to the floor; False: the art draws the walls down to `foot`
#   solids    boxes (u0, u1, v0, v1, z0, z1) that stop the body too: a wing, an outside stair (some boxes, each more than a step higher than the last), a bench, a pillar
#   lights    the lights of the house (u, v, z, range, strength), lit but by day and in the storm: a lamp's stands before the wall it lights (0.4 m), a room's inside its panes. A pool reaches
#             0.45 of the range ([lighting] lamp_pool); under the strength 5 a light has no halo. The game draws the 64 that count most for the eye (render/Lights.h)
HOUSE = dict(roof='gable', along=True, low='back', over=0.45, pitch=32.0, parapet=0.5, chimney=None, door=0.0, plinth=True, solids=(), lights=())

HOUSES = dict(
    c=dict(                                                                # narrow high gables; the galleries stand over 2.4 m, so they need no box
        sayo=dict(eave=8.85, along=False, pitch=38.0, over=0.5, door=0.76,
                  lights=((0.76, -0.22, 2.15, 8.0, 4.9), (1.55, -0.95, 4.2, 6.0, 3.0))),                             # in the arch, by the finished lantern
        ana=dict(eave=6.1, pitch=36.0, over=0.5, door=0.3,                  # the glazed bay, the bench, the low wing toward the sea
                 solids=((-2.85, -0.8, -0.95, 0.0, -0.4, 2.8), (2.0, 2.9, -0.46, 0.0, -0.4, 0.48), (2.95, 4.5, 1.7, 4.9, -1.6, 2.5)),
                 lights=((-2.30, -0.62, 1.95, 8.0, 4.9), (-1.38, -0.62, 1.75, 8.0, 4.9), (1.05, -0.55, 2.05, 8.0, 4.6))),    # two in the bay, the brightest room of the court (under 5 a light has no halo), the lamp by the door
        stall_w=dict(eave=3.3, along=False, pitch=38.0, over=0.45, door=-1.05,
                     solids=((-1.12, 1.12, 6.0, 7.05, -5.4, -2.3),),                                               # the porch of the store door
                     lights=((0.78, 0.10, 2.0, 7.0, 4.0), (-0.24, -0.5, 2.05, 7.0, 3.0))),     # in the hatch, by the door (its store door has none: the light of the stair is the mason's, parts/lintel.py)
        stall_e=dict(eave=5.7, along=False, pitch=40.0, over=0.4, door=-0.5, chimney=dict(u=0.55, v=3.9, side=0.5, up=0.7),
                     solids=((0.33, 1.2, -0.46, 0.0, -0.4, 0.48),), lights=((0.0, 6.45, 3.9, 7.0, 4.5), (0.2, -0.5, 2.05, 7.0, 3.0))),     # in the glazed box, by the door
    ),
    west=dict(
        aji=dict(eave=3.6, along=False, pitch=38.0, over=0.5, door=1.6, chimney=dict(u=1.25, v=3.6, side=0.6, up=0.5),
                 solids=((-4.35, -2.6, 0.95, 4.35, -2.7, 2.6),),             # the lower room toward the harbour
                 lights=((0.70, -0.55, 2.0, 8.0, 4.0), (-0.75, 0.62, 1.75, 6.0, 3.5))),                              # by the door, behind the net
        buri=dict(eave=6.6, along=False, pitch=38.0, over=0.5, door=-1.42,   # the basin, the seat, the smokehouse toward the lane, the lemon tree
                  solids=((-0.24, 0.60, -0.54, 0.0, -0.4, 0.8), (0.87, 2.37, -0.46, 0.0, -0.4, 0.48), (2.5, 4.05, 1.35, 3.8, -0.4, 2.6), (-3.28, -2.68, -0.25, 0.35, -0.4, 1.0)),
                  lights=((-0.42, -0.55, 2.05, 8.0, 4.9), (1.56, -0.5, 1.75, 6.0, 3.0), (0.5, 0.55, 5.6, 7.0, 3.5))),       # by the door, before the lit window, in the loft
    ),
    mule=dict(                                                             # the low parts of the two face each other; iwa's stair stands before her front
        iwa=dict(eave=4.7, along=False, pitch=36.0, door=1.35, solids=((-0.67, 0.2, -0.98, 0.0, -0.4, 0.62), (-2.5, -0.67, -0.98, 0.0, -0.4, 1.3)),
                 lights=((1.35, -0.75, 2.15, 8.0, 4.9), (1.3, 0.85, 4.3, 7.0, 4.9))),                                # by the door, in the room of the deep window
        masu=dict(eave=5.7, along=False, pitch=38.0, door=1.7, chimney=dict(u=1.18, v=3.3, side=0.62, up=0.1),
                  lights=((0.95, -0.70, 2.10, 8.0, 4.9), (-0.8, 0.55, 4.6, 7.0, 4.9))),                               # by the door, in the loft behind the bream
    ),
    north=dict(                                                            # tobi and hamo on the north-west court, shira on the north-east
        tobi=dict(eave=6.0, along=False, pitch=38.0, over=0.5, door=0.3, chimney=dict(u=-1.4, v=3.3, side=0.55, up=0.35),
                  lights=((1.7, -0.55, 1.95, 5.5, 4.8), (0.3, 0.45, 4.3, 5.5, 2.4))),           # by the door, on the stage
        hamo=dict(eave=4.4, along=False, pitch=38.0, over=0.5, door=-1.0,       # its ridge off the middle, the slope toward the sea long and low; the posts of the vine, the double seat
                  solids=((1.0, 1.25, -1.35, -1.1, -0.4, 2.4), (2.9, 3.15, -1.35, -1.1, -0.4, 2.4), (1.0, 2.8, -0.46, 0.0, -0.4, 0.48)),
                  lights=((0.30, -0.6, 1.95, 5.5, 4.8), (-1.0, -0.45, 4.0, 5.0, 1.8))),          # by the door, before the robes
        shira=dict(eave=5.3, pitch=36.0, over=0.5, door=0.85,                   # the kitchen with its counter and its chimney, the bench
                   solids=((2.95, 5.6, 0.5, 4.0, -7.0, 2.5), (3.1, 4.95, 0.0, 0.5, -0.4, 0.95), (-2.35, -0.75, -0.46, 0.0, -0.4, 0.48)),
                   lights=((1.88, -0.5, 1.92, 5.5, 4.8), (4.0, 0.75, 2.0, 5.5, 2.6))),          # by the door, in the hatch
    ),
)
ROWS = {tag: row for court in HOUSES.values() for tag, row in court.items()}


def slope_rise(n, w, d):
    """How high the top of a roof of the numbers `n` stands over its eave, on a house `w` along the front and `d` deep. Every slope starts at the eave, at the edge of the overhang."""
    if n['roof'] == 'flat':
        return n['parapet']
    if n['roof'] == 'lean':
        run = (d if n['low'] in ('front', 'back') else w) + 2 * n['over']
    elif n['roof'] == 'hip':
        run = min(w, d) / 2 + n['over']
    else:
        run = (d if n['along'] else w) / 2 + n['over']
    return run * math.tan(math.radians(n['pitch']))


def numbers(tag, w, d):
    """The numbers of a house of a court (the keys of HOUSE, `eave` and `rise`)."""
    n = dict(HOUSE, **ROWS[tag])
    if n['roof'] == 'hip':
        n['along'] = w >= d
    n['rise'] = slope_rise(n, w, d)
    return n
