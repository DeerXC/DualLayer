"""Tests of the paper plan (tools/map/plan), from the project root:  python -m unittest discover -s tools/map/tests

They hold the paper gate of the slice and a lesson of the harbour that the plan must keep (docs/DESIGN.md 8.8): the crate is a floor only once it is pushed.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from plan import checks, harbour  # noqa: E402


class PlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = harbour.slice_plan()

    def test_paper_gate(self):
        results, _ = checks.run(self.plan)
        self.assertEqual([r for r in results if not r[1] and r[0] not in checks.KNOWN_OPEN], [])

    def test_the_crate_is_a_floor_once_it_is_pushed(self):
        seen, _ = checks.reach(self.plan, acts_allowed=())
        self.assertNotIn('stone', seen)
        seen, _ = checks.reach(self.plan, acts_allowed=('crate',))
        self.assertIn('stone', seen)


if __name__ == '__main__':
    unittest.main()
