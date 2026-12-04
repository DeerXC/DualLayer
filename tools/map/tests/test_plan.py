"""Tests of the paper plan of map v5 (tools/map/plan), from the project root:  python -m unittest discover -s tools/map/tests

They hold the paper gate of the slice and the lessons of the harbour that the plan must keep (docs/DESIGN.md 8.1, 8.2): the heap shuts the west quay in B, the upper
room of the office is reached in B only by the stone, the end of the pier only by the lantern, the Alba's deck only after the gate.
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
        self.assertEqual([r for r in results if not r[1]], [])

    def test_the_heap_shuts_the_west_quay_in_b(self):
        stay, _ = checks.reach(self.plan, acts_allowed=(), lantern=False, switch=False)
        self.assertNotIn(('quay_w', 'B'), stay)
        seen, _ = checks.reach(self.plan, acts_allowed=())
        self.assertIn(('quay_w', 'B'), seen)                      # the switch opens it

    def test_the_lessons_of_the_harbour(self):
        seen, _ = checks.reach(self.plan, acts_allowed=(), lantern=False)
        self.assertNotIn(('office_u', 'B'), seen)                 # the upper room: the stone (T2)
        self.assertNotIn(('pier_end', 'B'), seen)                 # the pier end: the lantern (T3)
        self.assertNotIn(('alba', 'B'), seen)                     # the Alba: Q1
        seen, flags = checks.reach(self.plan, acts_allowed=('crate',), lantern=False)
        self.assertIn(('office_u', 'B'), seen)
        seen, flags = checks.reach(self.plan, acts_allowed=(), lantern=True)
        self.assertIn(('pier_end', 'B'), seen)
        seen, flags = checks.reach(self.plan)
        self.assertIn(('alba', 'B'), seen)

    def test_every_district_has_both_moments_of_ways(self):
        for d in ('harbour', 'market'):
            ps = [p for p in self.plan.platforms if p.district == d]
            self.assertTrue(any('A' == p.moments for p in ps), d)
            self.assertTrue(any('B' == p.moments for p in ps), d)


if __name__ == '__main__':
    unittest.main()
