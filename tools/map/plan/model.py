"""The island as platforms and the edges between them (docs/DESIGN.md 7.4, 14: the proposal of map v5).

A platform is a level or sloped floor that the body stands on: a quay, a lane, a stair, a roof, a room, a rock. An edge says how two platforms are joined, by the
heights of 7.4 or by a thing (a stair, a ladder, a plank, rubble). Every platform and every thing says in which moments it exists; some exist only once an act has
been done (the stone after the crate is pushed) or while the lantern holds them (the end of the pier).

Edges come from two places:
    declared   an Edge of the data (a door, a stair, a ladder, a plank, a wall that closes a contact): its kind is checked against the heights at its point
    contact    two platforms of one moment whose outlines touch over 0.8 m: classified by 7.4 from the heights along the contact (step, climb, drop),
               and a fault where the higher top is 2.0 to 2.6 m over the lower (nothing with a top is built there)
Lengths are metres in the plan of the island: x east, y north, z up.
"""
from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box

STEP = 0.45            # a step: walked (DESIGN 7.4)
CLIMB = 2.0            # a ledge: climbed
BAND = 2.6             # nothing with a top between CLIMB and BAND
GRIP = 3.0             # a marked ledge: caught by a jump (DESIGN 3.7), only as a declared edge
TOUCH = 0.5            # outlines closer than this touch (the thickness of a wall or a kerb)
CONTACT = 0.8          # a contact shorter than this is a corner, not a way
GRADE_DEG = dict(street=24, ramp=27, stair=32, path=32, rubble=32, rock=32)


@dataclass
class Platform:
    """A floor. z is a number (level) or (axis points, heights): a ramp whose height at a point is that of its axis at the nearest point."""
    id: str
    poly: Polygon
    z: object
    district: str
    kind: str = 'street'            # street, stair, ramp, roof, room, deck, rock, rubble, block, terrace
    moments: str = 'AB'
    name: str = ''
    after: str = ''                 # exists only once this act is done (in the moments it lists)
    held: str = ''                  # exists in B while the lantern stands at this place in A
    exit: str = ''                  # leaves the slice here (the rest of the island), so it is not a dead end
    contact: bool = True            # False: it joins the others only by declared edges (a flight of a winding stair lies over the others in plan)
    grade: float = None             # the steepest slope in degrees, when the platform comes from a carved way that measured it (a bend is shorter than its arc)

    def __post_init__(self):
        if isinstance(self.z, tuple):
            pts, zs = self.z
            self._axis = LineString(pts)
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(pts, float), axis=0).T))]
            self._d = d; self._zs = np.asarray(zs, float)

    @property
    def level(self):
        return not isinstance(self.z, tuple)

    def z_at(self, x, y):
        if self.level:
            return float(self.z)
        return float(np.interp(self._axis.project(Point(x, y)), self._d, self._zs))

    def z_range(self):
        return (float(self.z), float(self.z)) if self.level else (float(self._zs.min()), float(self._zs.max()))

    def grade_deg(self):
        """The steepest slope of the axis, in degrees (0 for a level floor)."""
        if self.level:
            return 0.0
        if self.grade is not None:
            return self.grade
        dz = np.abs(np.diff(self._zs)); dd = np.diff(self._d)
        return float(np.degrees(np.arctan((dz / np.maximum(dd, 1e-6)).max())))

    def exists(self, moment, flags):
        if moment not in self.moments and not (moment == 'B' and self.held and self.held in flags):
            return False
        return not self.after or self.after in flags


@dataclass
class Edge:
    """A declared join at point `at`: kind is step, climb, grip (a marked ledge), drop (a to b only), door, stair, ladder, plank, rubble or wall (closed)."""
    a: str
    b: str
    kind: str
    at: tuple
    moments: str = 'AB'
    after: str = ''
    name: str = ''


@dataclass
class Act:
    """An act of A: done at platform `where` (reached in A), it sets the flag `id`. `needs`: flags that must be set first (a thing to give).
    `answers`: the question it answers ('' for a lesson of the harbour, a take or a favour, which the player may do before any question is answered)."""
    id: str
    where: str
    name: str
    needs: tuple = ()
    answers: str = ''


@dataclass
class Spot:
    """A thing to find (DESIGN 7.7): kind is view, story, clue, reward, act, person, mark, way, landmark or favour."""
    id: str
    platform: str
    xy: tuple
    kind: str
    text: str
    moments: str = 'AB'
    question: str = ''
    after: str = ''


@dataclass
class Plan:
    platforms: list
    edges: list
    acts: list
    points: list
    start: tuple                     # (platform, moment)
    districts: dict = field(default_factory=dict)      # district -> its outline, for the drawing

    def by_id(self):
        return {p.id: p for p in self.platforms}


# ---------------------------------------------------------------------------------------------------- shapes

def rect(x0, y0, x1, y1):
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def strip(points, width):
    """A band of `width` along a polyline, with square ends."""
    return LineString(points).buffer(width / 2, cap_style=2, join_style=2)


def band(f, x0, x1, d0, d1, step=1.0):
    """The band between the curves y = f(x) + d0 and y = f(x) + d1 for x0 <= x <= x1 (the quay and the rows along it)."""
    xs = np.append(np.arange(x0, x1, step), x1)
    return Polygon([(x, f(x) + d0) for x in xs] + [(x, f(x) + d1) for x in xs[::-1]])
