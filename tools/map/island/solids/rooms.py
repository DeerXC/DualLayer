"""The rooms a body enters, square to the island's axes, each inside its walls: where its floor has to lie open (sense.py over_a_floor)."""
from collections import namedtuple

from .. import spec
from . import church, cottage, hall, hut, office, tower

Room = namedtuple("Room", "name x0 y0 x1 y1 floor")       # its extent in x and y and the height of its floor over the sea, metres


def entered_rooms():
    """Every room with four walls. The lighthouse is round and its floor is its stair's foot; the cellar's walls are drawn stone by stone: neither is here."""
    w, o, h, t = church.TH, spec.OFFICE, 0.4, tower.TH
    front, back = o["y0"] + office.WALL, o["y0"] + o["depth"] - office.WALL
    cx, cy = spec.HUT["c"]
    return [Room("nave", church.X0 + w, church.Y0 + w, church.X1 - w, church.Y1 - w, spec.CHURCH_FLOOR),
            Room("tower", tower.XA + t, tower.YA + t, tower.XB - t, tower.YB - t, spec.CHURCH_Z),
            Room("hut", cx - hut.HALF + hut.WALL, cy - spec.HUT["d"] / 2 + hut.WALL, cx + hut.HALF - hut.WALL, cy + spec.HUT["d"] / 2 - hut.WALL, hut.FLOOR),
            Room("office", o["x0"] + office.WALL, front, o["x1"] - office.WALL, back, spec.QUAY_Z),
            Room("office upper", o["x0"] + office.WALL, front, o["x1"] - office.WALL, back, spec.QUAY_Z + o["sill"]),
            Room("hall upper", hall.X0 + h, hall.Y0 + h, hall.X1 - h, hall.Y1 - h, hall.FLOOR),
            Room("cottage", cottage.cottage_x(-cottage.HALF + cottage.WALL), cottage.cottage_y(cottage.WALL), cottage.cottage_x(cottage.HALF - cottage.WALL),
                 cottage.cottage_y(cottage.D - cottage.WALL), cottage.FLOOR)]
