"""The sea gate: that what is drawn shut could be raised, and that nothing of it leaves its bodies in a way (island/parts/seagate.py, island/solids/gate.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

from island import spec  # noqa: E402
from island.parts import seagate  # noqa: E402
from island.solids import gate  # noqa: E402

G, W = spec.SEA_GATE, spec.GATE_WORK


class SeaGateTest(unittest.TestCase):
    def test_the_leaf_can_rise(self):
        """The large wheel turns beside the leaf and inside the girder, so the leaf goes up past both by its whole rise, still held by its guides and under the axle's reach."""
        q, lift, rise = gate.portcullis_down(), W["wheel"]["lift"], W["rise"]
        self.assertGreater(lift["x"] - 0.055, G["portcullis"]["half"])
        self.assertLess(lift["x"] + 0.055, W["girder"]["x"] - 0.12)
        self.assertLess(W["leaf"]["rails"][1] + 0.4 + rise, W["wheel"]["z"] + 0.2)
        self.assertLess(q.z0 + rise, W["guide_top"] - 1.0)
        self.assertGreater(q.z0 + rise, spec.BOAT["mast"] + 1.0)                      # a fishing boat goes under it with its mast up

    def test_the_weight_stops_over_the_mole(self):
        fall = W["rise"] * W["wheel"]["weight"] / W["wheel"]["lift"]["r"]
        for b in gate.weights():
            self.assertGreater(b.z0 - fall, spec.MOLE_TOP + 0.1)
            self.assertGreaterEqual(b.z0 - fall, W["weight_rail"][0] - 0.05)

    def test_each_chain_falls_from_the_rim_of_its_wheel(self):
        for (y, inn), b in zip(seagate.ends(), gate.weights()):
            c = gate.axle_y(y, inn)
            self.assertAlmostEqual(abs(0.5 * (b.y0 + b.y1) - c), W["wheel"]["weight"])
            edge = gate.portcullis_down().y0 if inn > 0 else gate.portcullis_down().y1
            self.assertAlmostEqual(abs(c + inn * W["wheel"]["lift"]["r"] - edge), 0.4)

    def test_what_is_drawn_near_a_way_has_a_body(self):
        """Up to the height of a head every corner lies within 0.35 m of a body: the crank and the winch stand behind their rail."""
        p = np.unique(np.round(seagate.seagate_of()[0].reshape(-1, 3), 2), axis=0)
        p = p[(p[:, 2] > spec.QUAY_Z) & (p[:, 2] < spec.QUAY_Z + 1.8)]
        inside = np.zeros(len(p), bool)
        for b in gate.piers() + gate.weights() + gate.wing() + gate.winch_rail() + [gate.portcullis_down()]:
            low, high = np.array([b.x0, b.y0]) - 0.35, np.array([b.x1, b.y1]) + 0.35
            inside |= ((p[:, :2] >= low) & (p[:, :2] <= high)).all(1)
        self.assertEqual(int((~inside).sum()), 0, p[~inside][:5])


if __name__ == "__main__":
    unittest.main()
