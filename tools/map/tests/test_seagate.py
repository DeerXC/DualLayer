"""The sea gate: that its leaf can be where each moment has it, and that nothing of it leaves its bodies in a way (island/parts/seagate.py, island/solids/gate.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

import dlt  # noqa: E402
import town  # noqa: E402
from island import spec  # noqa: E402
from island.mesh import Mesh  # noqa: E402
from island.parts import harbour, seagate  # noqa: E402
from island.solids import gate  # noqa: E402

G, W = spec.SEA_GATE, spec.GATE_WORK
RAISED = spec.GATE_RAISED


class SeaGateTest(unittest.TestCase):
    def test_the_leaf_can_rise(self):
        """The large wheel turns beside the leaf and inside the girder, so the leaf goes up past both, still held by its guides and by a chain that hangs under the axle."""
        lift, top = W["wheel"]["lift"], max(RAISED.values())
        self.assertGreater(lift["x"] - 0.055, G["leaf"]["half"])
        self.assertLess(lift["x"] + 0.055, W["girder"]["x"] - 0.12)
        self.assertLess(gate.leaf(top).z0 + W["leaf"]["held"] + 0.3, W["wheel"]["z"])
        self.assertLess(gate.leaf(top).z1, W["guide_top"])

    def test_each_moment_has_the_leaf_where_its_reason_wants_it(self):
        """Open by day, with a fishing boat's mast under it; before the warning is heard a hull still passes; the warning that closes the harbour brings it to the sill, and the surge is higher than it."""
        self.assertEqual(set(RAISED), {"noon", "evening", "festival", "broken", "mended"})
        self.assertGreater(gate.leaf(RAISED["noon"]).z0, spec.BOAT["mast"] + 1.0)
        for moment in ("evening", "festival", "broken"):
            self.assertGreater(gate.leaf(RAISED[moment]).z0, spec.WATER_Z + spec.BOAT["depth"] + spec.BOAT["bow"] + 0.5)
        down = gate.leaf(RAISED["mended"])
        self.assertLess(down.z0, spec.WATER_Z - 0.5)
        self.assertGreater(down.z1, spec.MOLE_TOP)
        self.assertLess(down.z1, spec.WATER_Z + 2.6)                                  # (the surge of DESIGN 5.1)

    def test_every_moment_shows_one_leaf(self):
        masks = [states for _up, states in town.gate_places()]
        self.assertEqual(sum(masks), dlt.INTACT | dlt.NIGHT_MENDED | dlt.NIGHT_BROKEN)
        for states in masks:
            self.assertIn(states, dlt.POLYGON_MASKS)

    def test_the_leaf_is_no_bridge(self):
        """The body of the leaf reaches the top of the piers in every moment, so nobody walks over its edge from the mole to the quay."""
        for raised in sorted(set(RAISED.values())):
            m = Mesh()
            harbour.sea_gate_at(m, raised)
            v = m.arrays()[0].reshape(-1, 3)
            over_water = v[np.abs(v[:, 0] - spec.SEA_GATE_X) < 0.2]
            self.assertGreaterEqual(over_water[:, 2].max(), G["pier"]["top"] - 1e-6)

    def test_the_weight_stops_over_the_mole(self):
        for raised in RAISED.values():
            for b in gate.weights(raised):
                self.assertGreater(b.z0, spec.MOLE_TOP + 0.1)
                self.assertGreaterEqual(b.z0, W["weight_rail"][0] - 0.05)

    def test_the_signal_stands_clear_of_the_wheels(self):
        """Its three lamps hang one over the other, all of them over the rim of the largest wheel, so the harbour sees them from every side."""
        spots = seagate.signal_spots()
        self.assertEqual(len(spots), 3)
        self.assertGreater(spots[0][2], W["wheel"]["z"] + W["wheel"]["lift"]["r"])
        for a, b in zip(spots, spots[1:]):
            self.assertTrue(np.allclose(a[:2], b[:2]))
            self.assertGreater(b[2] - a[2], W["signal"]["glass"] + 0.25)

    def test_each_chain_falls_from_the_rim_of_its_wheel(self):
        down = gate.leaf(0.0)
        for (y, inn), b in zip(seagate.ends(), gate.weights(0.0)):
            c = gate.axle_y(y, inn)
            self.assertAlmostEqual(abs(0.5 * (b.y0 + b.y1) - c), W["wheel"]["weight"])
            self.assertAlmostEqual(abs(c + inn * W["wheel"]["lift"]["r"] - (down.y0 if inn > 0 else down.y1)), 0.4)

    def test_what_is_drawn_near_a_way_has_a_body(self):
        """Up to the height of a head every corner lies within 0.35 m of a body: the crank and the winch stand behind their rail."""
        for raised in sorted(set(RAISED.values())):
            p = np.concatenate([seagate.seagate_of()[0], seagate.moving_of(raised)[0]])
            p = np.unique(np.round(p.reshape(-1, 3), 2), axis=0)
            p = p[(p[:, 2] > spec.QUAY_Z) & (p[:, 2] < spec.QUAY_Z + 1.8)]
            inside = np.zeros(len(p), bool)
            for b in gate.piers() + gate.weights(raised) + gate.wing() + gate.winch_rail() + [gate.leaf(raised)]:
                low, high = np.array([b.x0, b.y0]) - 0.35, np.array([b.x1, b.y1]) + 0.35
                inside |= ((p[:, :2] >= low) & (p[:, :2] <= high)).all(1)
            self.assertEqual(int((~inside).sum()), 0, p[~inside][:5])


if __name__ == "__main__":
    unittest.main()
